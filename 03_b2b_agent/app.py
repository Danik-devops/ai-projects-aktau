from contextlib import asynccontextmanager
import os
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import config
import db
from rate_limiter import RateLimiter, get_client_ip
import tools
from agent_service import AgentService

agent = AgentService()
rate_limiter = RateLimiter(
    max_requests=config.RATE_LIMIT_MAX_REQUESTS,
    window_seconds=config.RATE_LIMIT_WINDOW_SECONDS,
)


@asynccontextmanager
async def lifespan(app):
    db.init_db()
    yield


app = FastAPI(lifespan=lifespan)
app.mount('/static', StaticFiles(directory=config.BASE_DIR / 'static'), name='static')


class ChatRequest(BaseModel):
    session_id: str = Field(default_factory=lambda: str(uuid4()), min_length=1, max_length=100)
    message: str = Field(min_length=1)


class ResetRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=100)


@app.get('/health')
def health():
    return {'status': 'ok'}


@app.get('/')
def index():
    return FileResponse(config.BASE_DIR / 'static' / 'index.html')


@app.post('/api/chat')
def chat(request: ChatRequest, http_request: Request):
    if len(request.message) > config.MAX_MESSAGE_LENGTH:
        raise HTTPException(
            status_code=429,
            detail=f'Слишком длинное сообщение: максимум {config.MAX_MESSAGE_LENGTH} символов.',
        )
    client_ip = get_client_ip(http_request)
    if not rate_limiter.allow(client_ip):
        raise HTTPException(
            status_code=429,
            detail='Превышен лимит запросов: не более 10 сообщений в минуту. Попробуйте позже.',
        )
    try:
        return {**agent.chat(request.session_id, request.message), 'session_id': request.session_id}
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.post('/api/reset')
def reset(request: ResetRequest):
    agent.reset(request.session_id)
    return {'ok': True}


@app.get('/api/leads')
def leads(limit: int = 10):
    return tools.get_recent_leads(limit)


if __name__ == '__main__':
    import uvicorn

    uvicorn.run('app:app', host='0.0.0.0', port=int(os.environ.get('PORT', '8002')))

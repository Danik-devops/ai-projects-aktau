from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import config
import db
import tools
from agent_service import AgentService

agent = AgentService()


@asynccontextmanager
async def lifespan(app):
    db.init_db()
    yield


app = FastAPI(lifespan=lifespan)
app.mount('/static', StaticFiles(directory=config.BASE_DIR / 'static'), name='static')


class ChatRequest(BaseModel):
    session_id: str = Field(default_factory=lambda: str(uuid4()), min_length=1, max_length=100)
    message: str = Field(min_length=1, max_length=10000)


class ResetRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=100)


@app.get('/')
def index():
    return FileResponse(config.BASE_DIR / 'static' / 'index.html')


@app.post('/api/chat')
def chat(request: ChatRequest):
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

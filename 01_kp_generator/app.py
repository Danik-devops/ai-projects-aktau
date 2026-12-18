from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from gemini_service import generate_kp

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="ИИ-генератор КП для B2B")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class GenerateRequest(BaseModel):
    company_name: str = Field(..., min_length=1, max_length=120)
    raw_request: str = Field(..., min_length=3, max_length=4000)
    tone: Literal["business", "whatsapp"] = "business"


class GenerateResponse(BaseModel):
    proposal: str
    model: str


@app.get("/")
def index() -> FileResponse:
    """Serve the mobile-first web interface."""
    return FileResponse(STATIC_DIR / "index.html")


@app.post("/api/generate", response_model=GenerateResponse)
def api_generate(payload: GenerateRequest) -> GenerateResponse:
    """Generate a structured B2B commercial proposal."""
    try:
        proposal, model_name = generate_kp(
            company_name=payload.company_name.strip(),
            raw_request=payload.raw_request.strip(),
            tone=payload.tone,
        )
        return GenerateResponse(proposal=proposal, model=model_name)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

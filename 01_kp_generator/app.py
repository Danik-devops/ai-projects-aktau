from pathlib import Path
from typing import Any, Literal, Union
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from gemini_service import generate_kp, generate_kp_structured, load_price_list

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="ИИ-генератор КП и смет для B2B")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class QuoteItem(BaseModel):
    name: str
    unit: str
    qty: Union[int, float]
    price: int


class GenerateRequest(BaseModel):
    company_name: str = Field(..., min_length=1, max_length=120)
    raw_request: str = Field(..., min_length=3, max_length=4000)
    tone: Literal["business", "whatsapp"] = "business"
    include_vat: bool = True


class GenerateResponse(BaseModel):
    proposal: str
    model: str
    title: str = "Коммерческое предложение"
    intro: str = ""
    items: list[QuoteItem] = []
    terms: list[str] = []
    closing: str = ""


@app.get("/")
def index() -> FileResponse:
    """Serve the mobile-first web interface."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/price-list")
def api_price_list() -> list[dict[str, Any]]:
    """Return base KZT price list."""
    return load_price_list()


@app.post("/api/generate", response_model=GenerateResponse)
def api_generate(payload: GenerateRequest) -> GenerateResponse:
    """Generate a structured B2B commercial proposal and KZT estimate."""
    try:
        result, model_name = generate_kp_structured(
            company_name=payload.company_name.strip(),
            raw_request=payload.raw_request.strip(),
            tone=payload.tone,
            include_vat=payload.include_vat,
        )
        return GenerateResponse(
            proposal=result["proposal"],
            model=model_name,
            title=result["title"],
            intro=result["intro"],
            items=result["items"],
            terms=result["terms"],
            closing=result["closing"],
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
from dataclasses import asdict
from pathlib import Path
from uuid import uuid4
from collections import OrderedDict

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from parser import parse_document
from rag_engine import chunk_pages, search
import gemini_service

app = FastAPI(title='ИИ-аудитор договоров')
documents = OrderedDict()
MAX_BYTES = 15 * 1024 * 1024


class Question(BaseModel):
    document_id: str
    question: str


class AuditRequest(BaseModel):
    document_id: str


def get_chunks(document_id):
    if document_id not in documents:
        raise HTTPException(404, 'Документ не найден. Загрузите его снова.')
    return documents[document_id]


@app.post('/api/upload')
async def upload(file: UploadFile = File(...)):
    data = await file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, 'Размер файла превышает 15 МБ.')
    try:
        chunks = chunk_pages(parse_document(data, file.filename or ''))
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    document_id = str(uuid4())
    if len(documents) >= 50:
        raise HTTPException(503, "Достигнут лимит документов в памяти. Перезапустите сервер после завершения работы.")
    documents[document_id] = chunks
    return dict(document_id=document_id, sections=len({c.section for c in chunks if c.section != 'Без номера'}),
                chunks=len(chunks))


@app.post('/api/audit')
def audit(request: AuditRequest):
    chunks = get_chunks(request.document_id)
    try:
        return gemini_service.audit(chunks)
    except RuntimeError as exc:
        raise HTTPException(502, str(exc)) from exc


@app.post('/api/ask')
def ask(request: Question):
    chunks = get_chunks(request.document_id)
    if not request.question.strip():
        raise HTTPException(400, 'Введите вопрос.')
    matches = search(chunks, request.question)
    if not matches:
        return dict(answer='В тексте договора условие не найдено.', sources=[])
    try:
        result = gemini_service.answer(request.question, [c for c, score in matches])
        scores = {c.id: score for c, score in matches}
        result['sources'] = [dict(**asdict(c), score=scores[c.id]) for c in result['sources']]
        return result
    except RuntimeError as exc:
        raise HTTPException(502, str(exc)) from exc


app.mount('/', StaticFiles(directory=Path(__file__).parent / 'static', html=True), name='static')


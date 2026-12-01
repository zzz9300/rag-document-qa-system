import shutil
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend import db
from backend.rag import pipeline, qa, retriever, store

app = FastAPI(title="RAG文档问答系统")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

db.init()
retriever.rebuild()


class ChatRequest(BaseModel):
    question: str
    session_id: str | None = None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/stats")
def stats():
    return {"chunks": store.count()}


@app.post("/documents")
def upload_document(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "只支持PDF文件")
    save_path = Path("data/uploads") / file.filename
    save_path.parent.mkdir(parents=True, exist_ok=True)
    with open(save_path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    db.upsert_document(file.filename, "pending")
    background_tasks.add_task(pipeline.ingest_pdf, str(save_path), file.filename)
    return {"status": "pending", "file": file.filename}


@app.get("/documents")
def list_documents():
    return db.list_documents()


@app.delete("/documents/{filename}")
def delete_document(filename: str):
    store.delete_by_source(filename)
    db.delete_document(filename)
    retriever.rebuild()
    path = Path("data/uploads") / filename
    if path.exists():
        path.unlink()
    return {"status": "deleted", "file": filename}


@app.post("/chat")
def chat(req: ChatRequest):
    return qa.answer_question(req.question, req.session_id)


@app.post("/chat/stream")
def chat_stream(req: ChatRequest):
    return StreamingResponse(
        qa.answer_stream(req.question, req.session_id),
        media_type="text/event-stream",
    )


@app.get("/sessions/{session_id}/messages")
def session_messages(session_id: str):
    return db.get_messages(session_id)


dist = Path("frontend/dist")
if dist.exists():
    app.mount("/", StaticFiles(directory=dist, html=True), name="frontend")
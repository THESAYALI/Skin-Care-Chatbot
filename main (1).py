from typing import List, Optional
from fastapi import FastAPI
from pydantic import BaseModel
import rag

app = FastAPI(title="Skincare Chatbot API")


class Msg(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str
    history: Optional[List[Msg]] = []
    skin_type: Optional[str] = ""
    concerns: Optional[str] = ""


@app.on_event("startup")
def startup():
    rag.ingest("data")


@app.get("/health")
def health():
    return {"status": "ok", "chunks": rag.collection.count()}


@app.post("/ingest")
def ingest():
    return {"chunks_added": rag.ingest("data")}


@app.post("/chat")
def chat(req: ChatRequest):
    history = [m.model_dump() for m in req.history]
    reply = rag.answer(req.message, history, req.skin_type, req.concerns)
    return {"reply": reply}

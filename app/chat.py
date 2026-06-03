from fastapi import APIRouter
from pydantic import BaseModel

from app.rag_chat import ask_question

router = APIRouter()


class ChatRequest(BaseModel):
    question: str


@router.post("/chat")
def chat(request: ChatRequest):

    result = ask_question(request.question)

    return {
    "question": request.question,
    "answer": result["answer"],
    "sources": result["sources"]
}
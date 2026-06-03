from fastapi import FastAPI

from app.chat import router as chat_router
from app.uploader import router as upload_router

app = FastAPI(
    title="AI Chatbot using LLM & RAG"
)

app.include_router(chat_router)
app.include_router(upload_router)


@app.get("/")
def home():
    return {
        "message": "RAG Chatbot Running Successfully"
    }
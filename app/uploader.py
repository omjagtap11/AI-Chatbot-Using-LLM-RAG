from fastapi import APIRouter, UploadFile, File
import os
import tempfile

from app.pdf_loader import load_pdf
from app.chunker import chunk_text
from app.ingest_service import ingest_chunks

router = APIRouter()


@router.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):

    if not file.filename.endswith(".pdf"):
        return {"error": "Only PDF files are allowed"}

    temp_dir = tempfile.gettempdir()

    file_path = os.path.join(
        temp_dir,
        file.filename
    )

    with open(file_path, "wb") as f:
        f.write(await file.read())

    text = load_pdf(file_path)

    chunks = chunk_text(text)

    ingest_chunks(
        chunks,
        file.filename
    )

    return {
        "message": "PDF uploaded successfully",
        "chunks": len(chunks)
    }
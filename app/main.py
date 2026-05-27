import os
import shutil
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()

from app.schemas import AskRequest, AskResponse, IngestResponse, SourceChunk
from app.rag_chain import ask, extract_severity
from app.ingest import ingest_file
from app.gemini_client import get_active_model_name

app = FastAPI(
    title="Cyber Threat Intelligence API",
    description="RAG pipeline: ChromaDB + Sentence-Transformers + Gemma via Gemini API",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "data"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@app.get("/")
def root():
    return {
        "status": "running ✅",
        "active_model": get_active_model_name(),
        "endpoints": ["/ask", "/upload", "/stats", "/docs"]
    }


@app.post("/ask", response_model=AskResponse)
def ask_question(request: AskRequest):
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    if len(request.question) < 3:
        raise HTTPException(status_code=400, detail="Question too short")
    try:
        answer, source_docs = ask(request.question, top_k=request.top_k)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

    sources = [
        SourceChunk(
            content=doc.page_content[:300],
            source=doc.metadata.get("source", "unknown"),
            page=doc.metadata.get("page")
        )
        for doc in source_docs
    ]

    return AskResponse(
        question=request.question,
        answer=answer,
        sources=sources,
        severity=extract_severity(answer)
    )


@app.post("/upload", response_model=IngestResponse)
async def upload_file(file: UploadFile = File(...)):
    allowed = {".pdf", ".json", ".txt", ".md"}
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: {allowed}"
        )
    save_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(save_path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    try:
        chunks = ingest_file(save_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")
    return IngestResponse(
        message="File uploaded and ingested successfully ✅",
        chunks_created=chunks,
        filename=file.filename
    )


@app.get("/stats")
def stats():
    from app.vectorstore import get_vectorstore
    try:
        vs = get_vectorstore()
        count = vs._collection.count()
        return {
            "total_chunks": count,
            "active_model": get_active_model_name(),
            "status": "healthy ✅"
        }
    except Exception as e:
        return {"error": str(e), "total_chunks": 0}
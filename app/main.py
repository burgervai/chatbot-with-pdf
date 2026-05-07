from dotenv import load_dotenv
load_dotenv()

"""
PDF Intelligence System - API Server
FastAPI entry point
"""

import os
from pathlib import Path
from typing import Optional, List
from datetime import datetime

from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.config import APIConfig
from app.services.ingestion_service import ingestion_service
from app.services.query_service import query_service
from app.retrieval.vector_store import vector_store
from app.llm.gemini_client import gemini_client

# Initialize FastAPI
app = FastAPI(
    title="PDF Intelligence System",
    description="Ask questions about your PDF documents using AI",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=APIConfig.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============ Request/Response Models ============

class QueryRequest(BaseModel):
    """Query request model."""
    question: str
    document_id: Optional[str] = None


class QueryResponse(BaseModel):
    """Query response model."""
    answer: str
    summary: str
    key_points: List[str]
    citations: List[str]
    confidence: float
    sources: List[dict]
    processing_time: float
    success: bool
    visualization: Optional[str] = None
    related_questions: List[str] = []
    entities: List[dict] = []
    error_message: Optional[str] = None


class DocumentInfo(BaseModel):
    """Document info model."""
    document_id: str
    title: str
    num_chunks: int
    num_pages: int


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    llm_configured: bool
    documents_loaded: int
    chunks_loaded: int


# ============ API Endpoints ============

@app.get("/", tags=["Root"])
async def root():
    """Root endpoint."""
    return {
        "name": "PDF Intelligence System",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check():
    """Health check endpoint."""
    ready = query_service.check_ready()
    stats = ready['stats']['vector_store']

    return HealthResponse(
        status="healthy" if ready['ready'] else "degraded",
        llm_configured=ready['ready'],
        documents_loaded=stats['num_documents'],
        chunks_loaded=stats['num_chunks']
    )


@app.post("/upload", response_model=DocumentInfo, tags=["Documents"])
async def upload_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: Optional[str] = Form(None)
):
    """
    Upload and process a PDF file.

    - **file**: PDF file to upload
    - **title**: Optional document title
    """
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="File must be a PDF")

    # Read file
    content = await file.read()

    if len(content) > APIConfig.MAX_FILE_SIZE_MB * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Maximum size: {APIConfig.MAX_FILE_SIZE_MB}MB"
        )

    # Process in background
    def process():
        ingestion_service.ingest_from_bytes(
            content,
            file.filename,
            title
        )

    background_tasks.add_task(process)

    return DocumentInfo(
        document_id="processing",
        title=title or file.filename,
        num_chunks=0,
        num_pages=0
    )


@app.post("/ingest", response_model=DocumentInfo, tags=["Documents"])
async def ingest_pdf(
    file_path: str,
    title: Optional[str] = None
):
    """
    Ingest a PDF file from server path.

    - **file_path**: Server path to PDF file
    - **title**: Optional document title
    """
    path = Path(file_path)

    if not path.exists():
        raise HTTPException(status_code=404, detail="File not found")

    if not path.suffix.lower() == '.pdf':
        raise HTTPException(status_code=400, detail="File must be a PDF")

    result = ingestion_service.ingest_pdf(path, title)

    if result.status == 'failed':
        raise HTTPException(status_code=500, detail=result.errors[0])

    return DocumentInfo(
        document_id=result.document_id,
        title=result.document_title,
        num_chunks=result.num_chunks,
        num_pages=result.num_pages
    )


@app.get("/documents", response_model=List[DocumentInfo], tags=["Documents"])
async def list_documents():
    """List all processed documents."""
    stats = vector_store.get_stats()
    docs = []

    for doc_id in stats['documents']:
        chunks = vector_store.get_chunks_by_document(doc_id)
        pages = set()
        for c in chunks:
            pages.add(c.get('page_start', 0))
            pages.add(c.get('page_end', 0))

        docs.append(DocumentInfo(
            document_id=doc_id,
            title=doc_id,
            num_chunks=len(chunks),
            num_pages=len(pages)
        ))

    return docs


@app.delete("/documents/{document_id}", tags=["Documents"])
async def delete_document(document_id: str):
    """Delete a document."""
    success = ingestion_service.remove_document(document_id)

    if not success:
        raise HTTPException(status_code=404, detail="Document not found")

    return {"status": "deleted", "document_id": document_id}


@app.post("/query", response_model=QueryResponse, tags=["Query"])
async def query(request: QueryRequest):
    """
    Ask a question about uploaded documents.

    - **question**: Question to ask
    - **document_id**: Optional specific document to query
    """
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    # Check system readiness
    ready = query_service.check_ready()
    if not ready['ready']:
        raise HTTPException(
            status_code=503,
            detail="LLM not configured. Please set GEMINI_API_KEY."
        )

    result = query_service.ask(request.question, request.document_id)

    return QueryResponse(**result)


@app.get("/query/ready", tags=["Query"])
async def query_ready():
    """Check if query system is ready."""
    return query_service.check_ready()


# ============ Startup Event ============

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    # Try to load existing vector index
    try:
        vector_store.load()
    except Exception as e:
        print(f"Warning: Could not load existing index: {e}")

    # Try to configure Gemini
    try:
        gemini_client.configure()
    except Exception as e:
        print(f"Warning: Could not configure Gemini: {e}")


# ============ Run with Uvicorn ============

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=APIConfig.HOST,
        port=APIConfig.PORT,
        reload=APIConfig.DEBUG
    )

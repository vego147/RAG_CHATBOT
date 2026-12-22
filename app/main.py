from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4, UUID
import re

from fastapi import Depends, FastAPI, File, Header, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.config import settings
from app.database.connection import get_db
from app.database.repository import DocumentRepository, InquiryRepository
from app.ingestion.indexer import DocumentIndexer
from app.retrieval.embeddings import EmbeddingModel
from app.services.rag_service import RAGService
from app.security.firewall import validate_question

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".html", ".htm", ".txt", ".md"}


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Loading embedding model...")
    app.state.embedding_model = EmbeddingModel()
    print("Embedding model ready.")
    yield
    print("API shutting down.")


app = FastAPI(
    title="RAG Customer Support API",
    description="Single-client, document-grounded customer support chatbot.",
    version="1.1.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=20)


class Source(BaseModel):
    document: str
    pages: list[int] = Field(default_factory=list)


class ChatResponse(BaseModel):
    question: str
    answer: str
    sources: list[Source]
    status: str
    model: str | None = None
    retrieved_chunks: int


class InquiryRequest(BaseModel):
    email: EmailStr
    question: str = Field(min_length=1, max_length=2000)


def get_rag_service(request: Request, db: Session = Depends(get_db)) -> RAGService:
    return RAGService(db=db, embedding_model=request.app.state.embedding_model)


def require_admin(authorization: str | None = Header(default=None)):
    expected = settings.ADMIN_API_TOKEN
    if not expected:
        raise HTTPException(status_code=503, detail="Admin API is not configured. Set ADMIN_API_TOKEN.")
    supplied = authorization.removeprefix("Bearer ") if authorization else ""
    import hmac
    if not hmac.compare_digest(supplied, expected):
        raise HTTPException(status_code=401, detail="Invalid admin credentials.")


def document_payload(document, chunk_count: int | None = None):
    result = {
        "id": str(document.id),
        "filename": document.filename,
        "file_type": document.file_type,
        "status": document.status,
        "created_at": document.created_at.isoformat(),
    }
    if chunk_count is not None:
        result["chunks"] = chunk_count
    return result


@app.get("/health")
def health(request: Request):
    model_loaded = hasattr(request.app.state, "embedding_model")
    return {"status": "ok" if model_loaded else "starting", "embedding_model_loaded": model_loaded}


@app.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest, rag: RAGService = Depends(get_rag_service)):
    try:
        return rag.ask(question=payload.question, top_k=payload.top_k)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        # Do not expose database, provider, or internal exception details to customers.
        raise HTTPException(status_code=503, detail="The support service is temporarily unavailable.") from error


@app.post("/inquiries", status_code=201)
def create_inquiry(payload: InquiryRequest, db: Session = Depends(get_db)):
    try:
        question = validate_question(payload.question)
        inquiry = InquiryRepository(db).create(str(payload.email), question)
        return {"id": inquiry.id, "status": inquiry.status, "message": "Your question has been recorded. Our team can follow up by email."}
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@app.post("/documents/upload", dependencies=[Depends(require_admin)])
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    original_name = Path(file.filename or "upload").name
    extension = Path(original_name).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=415, detail=f"Unsupported file type. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}")

    storage_dir = Path(settings.DOCUMENTS_DIR).resolve()
    storage_dir.mkdir(parents=True, exist_ok=True)
    safe_stem = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(original_name).stem).strip("._") or "document"
    stored_path = storage_dir / f"{safe_stem}_{uuid4().hex[:10]}{extension}"
    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    total = 0
    try:
        with stored_path.open("wb") as destination:
            while True:
                block = await file.read(1024 * 1024)
                if not block:
                    break
                total += len(block)
                if total > max_bytes:
                    raise HTTPException(status_code=413, detail=f"File exceeds the {settings.MAX_UPLOAD_MB} MB limit.")
                destination.write(block)
        if total == 0:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")

        indexer = DocumentIndexer(db, request.app.state.embedding_model)
        result = indexer.index_file(stored_path)
        if result["status"] == "skipped":
            stored_path.unlink(missing_ok=True)
            existing = DocumentRepository(db).get_by_id(UUID(result["document_id"]))
            return {"status": "skipped", "message": "This document's content is already indexed.", "document": document_payload(existing) if existing else None}
        document = DocumentRepository(db).get_by_id(UUID(result["document_id"]))
        return {"status": "indexed", "chunks": result["chunks"], "document": document_payload(document)}
    except HTTPException:
        stored_path.unlink(missing_ok=True)
        raise
    except ValueError as error:
        stored_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        stored_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail="Document could not be processed.") from error
    finally:
        await file.close()


@app.get("/documents", dependencies=[Depends(require_admin)])
def list_documents(db: Session = Depends(get_db)):
    items = DocumentRepository(db).list_documents()
    return {"documents": [document_payload(item["document"], item["chunk_count"]) for item in items]}


@app.delete("/documents/{document_id}", dependencies=[Depends(require_admin)])
def delete_document(document_id: UUID, db: Session = Depends(get_db)):
    repository = DocumentRepository(db)
    document = repository.get_by_id(document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    stored_path = Path(document.source_path)
    repository.delete_document(document)
    db.commit()
    # Only remove files inside the configured document directory.
    root = Path(settings.DOCUMENTS_DIR).resolve()
    try:
        if stored_path.resolve().is_relative_to(root):
            stored_path.unlink(missing_ok=True)
    except OSError:
        pass
    return {"status": "deleted", "document_id": str(document_id)}


@app.post("/documents/reindex", dependencies=[Depends(require_admin)])
def reindex_documents(request: Request, db: Session = Depends(get_db)):
    root = Path(settings.DOCUMENTS_DIR).resolve()
    root.mkdir(parents=True, exist_ok=True)
    files = sorted(path for path in root.rglob("*") if path.is_file() and path.suffix.lower() in ALLOWED_EXTENSIONS)
    indexer = DocumentIndexer(db, request.app.state.embedding_model)
    indexed = skipped = failed = 0
    errors = []
    for path in files:
        try:
            result = indexer.index_file(path)
            if result["status"] == "indexed":
                indexed += 1
            else:
                skipped += 1
        except Exception:
            failed += 1
            errors.append(path.name)
    return {"found": len(files), "indexed": indexed, "skipped": skipped, "failed": failed, "failed_files": errors}


@app.get("/inquiries", dependencies=[Depends(require_admin)])
def list_inquiries(limit: int = 100, db: Session = Depends(get_db)):
    if not 1 <= limit <= 500:
        raise HTTPException(status_code=400, detail="limit must be between 1 and 500")
    inquiries = InquiryRepository(db).list_recent(limit)
    return {"inquiries": [{"id": item.id, "email": item.email, "question": item.question, "status": item.status, "created_at": item.created_at.isoformat()} for item in inquiries]}


app.mount("/widget", StaticFiles(directory="widget", html=True), name="widget")
app.mount("/admin", StaticFiles(directory="admin", html=True), name="admin")

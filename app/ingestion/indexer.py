import hashlib
from pathlib import Path

from sqlalchemy.orm import Session

from app.database.repository import DocumentRepository
from app.ingestion.loader import load_file
from app.ingestion.chunker import chunk_document
from app.retrieval.embeddings import EmbeddingModel


class DocumentIndexer:
    def __init__(self, db: Session, embedding_model: EmbeddingModel):
        self.db = db
        self.repository = DocumentRepository(db)
        self.embedding_model = embedding_model

    @staticmethod
    def calculate_checksum(file_path: Path) -> str:
        sha256 = hashlib.sha256()
        with file_path.open("rb") as file:
            for block in iter(lambda: file.read(1024 * 1024), b""):
                sha256.update(block)
        return sha256.hexdigest()

    def index_file(self, file_path: Path) -> dict:
        file_path = file_path.resolve()
        try:
            checksum = self.calculate_checksum(file_path)
            same_path = self.repository.get_by_source_path(str(file_path))
            if same_path and same_path.checksum != checksum:
                self.repository.delete_document(same_path)
                self.db.flush()

            existing_checksum = self.repository.get_by_checksum(checksum)
            if existing_checksum:
                existing_chunks = self.repository.get_document_chunks(existing_checksum.id)
                if existing_chunks:
                    # If a changed file at this path now duplicates another indexed
                    # file, commit removal of its stale prior index before skipping.
                    self.db.commit()
                    return {"status": "skipped", "reason": "Document content is already indexed.", "document_id": str(existing_checksum.id)}

            document = self.repository.get_by_checksum(checksum)
            if document is None:
                document = self.repository.create_document(
                    filename=file_path.name,
                    source_path=str(file_path),
                    file_type=file_path.suffix.lower().lstrip("."),
                    checksum=checksum,
                )

            loaded_documents = load_file(file_path)
            if not loaded_documents:
                raise ValueError("No content extracted from document.")

            chunks = []
            for loaded_document in loaded_documents:
                chunks.extend(chunk_document(loaded_document))
            if not chunks:
                raise ValueError("No chunks generated.")

            embeddings = self.embedding_model.embed_documents([chunk.content for chunk in chunks])
            self.repository.save_chunks(document=document, chunks=chunks, embeddings=embeddings)
            self.db.commit()
            return {"status": "indexed", "chunks": len(chunks), "document_id": str(document.id)}
        except Exception:
            self.db.rollback()
            raise

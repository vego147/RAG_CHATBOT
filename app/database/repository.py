from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.database.models import Document, Chunk, CustomerInquiry


class DocumentRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_checksum(self, checksum: str):
        return self.db.scalar(select(Document).where(Document.checksum == checksum))

    def get_by_source_path(self, source_path: str):
        return self.db.scalar(select(Document).where(Document.source_path == source_path))

    def get_by_id(self, document_id):
        return self.db.get(Document, document_id)

    def list_documents(self) -> list[dict]:
        statement = (
            select(Document, func.count(Chunk.id).label("chunk_count"))
            .outerjoin(Chunk, Chunk.document_id == Document.id)
            .group_by(Document.id)
            .order_by(Document.created_at.desc())
        )
        return [
            {"document": document, "chunk_count": count}
            for document, count in self.db.execute(statement).all()
        ]

    def create_document(self, filename: str, source_path: str, file_type: str, checksum: str) -> Document:
        document = Document(
            filename=filename,
            source_path=source_path,
            file_type=file_type,
            checksum=checksum,
            status="pending",
        )
        self.db.add(document)
        self.db.flush()
        return document

    def save_chunks(self, document: Document, chunks: list, embeddings) -> None:
        if len(chunks) != len(embeddings):
            raise ValueError("Number of chunks and embeddings must match.")
        for global_index, (chunk, embedding) in enumerate(zip(chunks, embeddings, strict=True)):
            self.db.add(Chunk(
                document_id=document.id,
                chunk_index=global_index,
                page_number=chunk.page_number,
                content=chunk.content,
                embedding=embedding.tolist(),
                chunk_metadata=chunk.metadata or {},
            ))
        document.status = "indexed"

    def delete_document(self, document: Document) -> None:
        self.db.delete(document)

    def get_document_chunks(self, document_id):
        statement = select(Chunk).where(Chunk.document_id == document_id).order_by(Chunk.chunk_index)
        return list(self.db.scalars(statement).all())


class InquiryRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, email: str, question: str) -> CustomerInquiry:
        inquiry = CustomerInquiry(email=email, question=question)
        self.db.add(inquiry)
        self.db.commit()
        self.db.refresh(inquiry)
        return inquiry

    def list_recent(self, limit: int = 100) -> list[CustomerInquiry]:
        statement = select(CustomerInquiry).order_by(CustomerInquiry.created_at.desc()).limit(limit)
        return list(self.db.scalars(statement).all())

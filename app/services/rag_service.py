
from sqlalchemy.orm import Session

from app.retrieval.embeddings import EmbeddingModel
from app.retrieval.retriever import Retriever
from app.generation.answer import generate_answer

from app.security.firewall import validate_question


class RAGService:
    def __init__(
        self,
        db: Session,
        embedding_model: EmbeddingModel,
    ):
        self.retriever = Retriever(
            db=db,
            embedding_model=embedding_model,
        )

    def ask(
        self,
        question: str,
        top_k: int = 5,
    ) -> dict:
        question = validate_question(question)

        retrieved_chunks = self.retriever.search(
            query=question,
            top_k=top_k,
        )
        
        result = generate_answer(
            question=question,
            retrieved_chunks=retrieved_chunks,
        )

        return {
            "question": question.strip(),
            "answer": result["answer"],
            "sources": result["sources"],
            "status": result["status"],
            "model": result.get("model"),
            "retrieved_chunks": len(retrieved_chunks),
        }

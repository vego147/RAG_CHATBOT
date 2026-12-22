
from app.database.connection import SessionLocal
from app.retrieval.embeddings import EmbeddingModel
from app.services.rag_service import RAGService


def main():
    question = (
        "What happens when an employee takes leave "
        "due to illness or a serious health condition?"
    )

    print("Loading embedding model...")
    embedding_model = EmbeddingModel()

    db = SessionLocal()

    try:
        rag = RAGService(
            db=db,
            embedding_model=embedding_model,
        )

        print("\nQuestion:", question)
        print("\nGenerating answer...\n")

        result = rag.ask(question, top_k=5)

        print("=" * 60)
        print("ANSWER")
        print("=" * 60)
        print(result["answer"])

        print("\nSOURCES")
        print("=" * 60)

        for source in result["sources"]:
            print(
                f"{source['document']} | "
                f"Page {source['page']}"
            )

        print("\nSTATUS:", result["status"])
        print("RETRIEVED CHUNKS:", result["retrieved_chunks"])
        print("MODEL:", result["model"])

    finally:
        db.close()


if __name__ == "__main__":
    main()

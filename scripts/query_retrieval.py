
from app.database.connection import SessionLocal
from app.retrieval.embeddings import EmbeddingModel
from app.retrieval.retriever import Retriever


def main():
    embedding_model = EmbeddingModel()
    db = SessionLocal()

    try:
        retriever = Retriever(
            db=db,
            embedding_model=embedding_model,
        )

        query = "What class of airfare is reimbursable for business travel?"

        results = retriever.search(
            query=query,
            top_k=10,
        )

        print(f"\nQuery: {query}")
        print(f"Retrieved {len(results)} chunks\n")

        for index, result in enumerate(results, start=1):
            print(f"--- Result {index} ---")
            print(f"Source: {result['source']}")
            print(f"Page: {result['page_number']}")
            print(f"Chunk Index: {result['chunk_index']}")
            print(f"Similarity: {result['similarity']:.4f}")
            print(f"Content:\n{result['content']}\n")
            print(f"Semantic Rank: {result['semantic_rank']}")
            print(f"Keyword Rank:  {result['keyword_rank']}")
            print(f"RRF Score:     {result['rrf_score']:.6f}")

    finally:
        db.close()


if __name__ == "__main__":
    main()


import json
from pathlib import Path

from app.database.connection import SessionLocal
from app.retrieval.embeddings import EmbeddingModel
from app.retrieval.retriever import Retriever


DATASET_PATH = Path("tests/data/retrieval_cases.json")
TOP_K = 10
K_VALUES = (5, 10)


def load_dataset():
    with DATASET_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


def precision_at_k(results, relevant_indexes, k):
    retrieved = results[:k]

    if not retrieved:
        return 0.0

    relevant_count = sum(
        result["chunk_index"] in relevant_indexes
        for result in retrieved
    )

    return relevant_count / len(retrieved)


def recall_at_k(results, relevant_indexes, k):
    if not relevant_indexes:
        return 0.0

    retrieved = {
        result["chunk_index"]
        for result in results[:k]
    }

    relevant_retrieved = retrieved.intersection(
        relevant_indexes
    )

    return len(relevant_retrieved) / len(relevant_indexes)


def main():
    dataset = load_dataset()

    if not dataset:
        print("Evaluation dataset is empty.")
        return

    embedding_model = EmbeddingModel()
    db = SessionLocal()

    metrics = {
        k: {
            "precision": [],
            "recall": [],
        }
        for k in K_VALUES
    }

    try:
        retriever = Retriever(
            db=db,
            embedding_model=embedding_model,
        )

        for case in dataset:
            query = case["query"]
            relevant_indexes = set(
                case["relevant_chunk_indexes"]
            )

            results = retriever.search(
                query=query,
                top_k=TOP_K,
            )

            print("\n" + "=" * 60)
            print(f"Test: {case['id']}")
            print(f"Query: {query}")

            for k in K_VALUES:
                precision = precision_at_k(
                    results,
                    relevant_indexes,
                    k,
                )

                recall = recall_at_k(
                    results,
                    relevant_indexes,
                    k,
                )

                metrics[k]["precision"].append(precision)
                metrics[k]["recall"].append(recall)

                print(f"\nPrecision@{k}: {precision:.2%}")
                print(f"Recall@{k}: {recall:.2%}")

            print("\nRetrieved chunks:")

            for rank, result in enumerate(results, start=1):
                is_relevant = (
                    result["chunk_index"] in relevant_indexes
                )

                marker = (
                    "RELEVANT" if is_relevant else "IRRELEVANT"
                )

                print(
                    f"{rank}. Chunk {result['chunk_index']} | "
                    f"Page {result['page_number']} | "
                    f"{result['similarity']:.4f} | "
                    f"{marker}"
                )

        print("\n" + "=" * 60)
        print("OVERALL EVALUATION")
        print(f"Queries evaluated: {len(dataset)}")

        for k in K_VALUES:
            average_precision = (
                sum(metrics[k]["precision"])
                / len(metrics[k]["precision"])
            )

            average_recall = (
                sum(metrics[k]["recall"])
                / len(metrics[k]["recall"])
            )

            print(f"\n--- K = {k} ---")
            print(f"Average Precision@{k}: {average_precision:.2%}")
            print(f"Average Recall@{k}: {average_recall:.2%}")

    finally:
        db.close()


if __name__ == "__main__":
    main()

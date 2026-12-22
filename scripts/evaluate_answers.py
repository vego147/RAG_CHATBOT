
import json
import re
from pathlib import Path

from app.database.connection import SessionLocal
from app.retrieval.embeddings import EmbeddingModel
from app.services.rag_service import RAGService


DATASET_PATH = Path("tests/data/answer_cases.json")


def load_dataset():
    with DATASET_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


def validate_citations(answer, sources):
    """
    Check whether citations in the answer correspond
    to source entries returned by the generator.
    """

    citation_pattern = (
        r"\[Source:\s*(.*?),\s*Page\s+(\d+)\]"
    )

    citations = re.findall(citation_pattern, answer)

    source_set = {
        (source["document"], str(source["page"]))
        for source in sources
        if source.get("document") and source.get("page") is not None
    }

    invalid = [
        citation
        for citation in citations
        if citation not in source_set
    ]

    return {
        "citation_count": len(citations),
        "invalid_citations": invalid,
        "valid": len(citations) > 0 and not invalid,
    }


def evaluate_case(rag, case):
    result = rag.ask(
        question=case["query"],
        top_k=5,
    )

    answer = result["answer"]

    citation_result = validate_citations(
        answer,
        result["sources"],
    )

    print("\n" + "=" * 75)
    print(f"TEST: {case['id']}")
    print(f"CATEGORY: {case['category']}")
    print(f"QUESTION: {case['query']}")

    print("\nANSWER:")
    print(answer)

    print("\nSOURCES:")
    for source in result["sources"]:
        print(
            f"- {source['document']} | "
            f"Page {source['page']}"
        )

    print("\nAUTOMATED CHECKS:")
    print(
        f"Citation consistency: "
        f"{'PASS' if citation_result['valid'] else 'CHECK'}"
    )
    print(
        f"Invalid citations: "
        f"{citation_result['invalid_citations']}"
    )
    print(
        f"Generation status: {result['status']}"
    )
    print(
        f"Retrieved chunks: {result['retrieved_chunks']}"
    )

    print("\nMANUAL REVIEW CRITERIA:")
    for criterion in case["review_criteria"]:
        print(f"[ ] {criterion}")

    return result


def main():
    dataset = load_dataset()

    if not dataset:
        print("Evaluation dataset is empty.")
        return

    print("Loading embedding model...")
    embedding_model = EmbeddingModel()

    db = SessionLocal()

    try:
        rag = RAGService(
            db=db,
            embedding_model=embedding_model,
        )

        for case in dataset:
            evaluate_case(rag, case)

    finally:
        db.close()

    print("\n" + "=" * 75)
    print("ANSWER EVALUATION COMPLETED")
    print(f"Cases evaluated: {len(dataset)}")
    print("Review factual correctness using the criteria above.")


if __name__ == "__main__":
    main()


from app.generation.answer import generate_answer


def main():
    question = (
        "What happens when an employee takes leave "
        "due to illness or a serious health condition?"
    )

    # Temporary test context.
    # Later this will come directly from Retriever.search().
    retrieved_chunks = [
        {
            "source": "Personnel Policies - sample_policy_and_procedures_manual.pdf",
            "page_number": 29,
            "content": """
            When an employee is taking leave because of
            their own serious health condition, the employee
            must comply with the documentary requirements
            of the CDC short term disability plan.

            When an employee is taking leave because of a
            family member's serious health condition, the
            employee must submit certification from a
            health care provider.

            The completed certification must be submitted
            within days of the requested leave, except in
            unusual circumstances.
            """,
        }
    ]

    result = generate_answer(question, retrieved_chunks)

    print("\nANSWER")
    print("=" * 60)
    print(result["answer"])

    print("\nSOURCES")
    print("=" * 60)

    for source in result["sources"]:
        print(f"{source['document']} | Page {source['page']}")

    print("\nSTATUS:", result["status"])


if __name__ == "__main__":
    main()

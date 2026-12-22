
from app.generation.llm_client import get_llm_client


def main():
    client, model = get_llm_client()

    print(f"Provider: {type(client).__name__}")
    print(f"Model: {model}")
    print("Sending test request...\n")

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "user",
                "content": "Explain RAG in exactly two sentences."
            }
        ],
        temperature=0.2,
        max_tokens=150,
    )

    print("Response:")
    print(response.choices[0].message.content)


if __name__ == "__main__":
    main()


from app.ingestion.loader import LoadedDocument
from app.ingestion.chunker import (
    ChunkConfig,
    chunk_document,
    chunk_documents,
)


def create_document(text):
    return LoadedDocument(
        content=text,
        source="refund_policy.pdf",
        title="Refund Policy",
        page_number=3,
        metadata={"format": "pdf"},
    )


def test_empty_document():
    document = create_document("")

    chunks = chunk_document(document)

    assert chunks == []


def test_chunk_size_limit():
    text = "This is a sentence. " * 200

    document = create_document(text)

    config = ChunkConfig(
        chunk_size=300,
        chunk_overlap=50,
    )

    chunks = chunk_document(document, config)

    assert len(chunks) > 1

    for chunk in chunks:
        assert len(chunk.content) <= 300


def test_metadata_preservation():
    document = create_document(
        "Customers can request refunds within 30 days."
    )

    chunks = chunk_document(document)

    assert chunks[0].source == "refund_policy.pdf"
    assert chunks[0].title == "Refund Policy"
    assert chunks[0].page_number == 3
    assert chunks[0].metadata["format"] == "pdf"


def test_chunk_ids_are_generated():
    document = create_document(
        "This is a refund policy."
    )

    chunks = chunk_document(document)

    assert chunks[0].chunk_id
    assert len(chunks[0].chunk_id) == 16


def test_multiple_documents():
    documents = [
        create_document("Refund policy information."),
        create_document("Shipping policy information."),
    ]

    chunks = chunk_documents(documents)

    assert len(chunks) == 2

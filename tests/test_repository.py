
from uuid import uuid4

from app.database.repository import DocumentRepository


def test_create_and_retrieve_document(db_session):
    repository = DocumentRepository(db_session)

    checksum = uuid4().hex

    document = repository.create_document(
        filename="refund_policy.pdf",
        source_path="data/documents/refund_policy.pdf",
        file_type="pdf",
        checksum=checksum,
    )

    db_session.commit()

    retrieved = repository.get_by_checksum(checksum)

    assert retrieved is not None
    assert retrieved.id == document.id
    assert retrieved.filename == "refund_policy.pdf"

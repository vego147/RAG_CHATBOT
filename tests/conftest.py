import pytest
from sqlalchemy.orm import sessionmaker

from app.database.connection import Base, engine
from app.database.models import Document, Chunk


@pytest.fixture
def db_session():
    Base.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    session = TestingSessionLocal()

    try:
        yield session
    finally:
        session.rollback()
        session.close()
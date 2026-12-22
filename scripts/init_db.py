from app.database.connection import Base, engine
from app.database.models import Document, Chunk, CustomerInquiry  # noqa: F401


def init_database():
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully.")


if __name__ == "__main__":
    init_database()

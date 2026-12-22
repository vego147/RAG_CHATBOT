import argparse
from pathlib import Path

from app.config import settings
from app.database.connection import SessionLocal
from app.database.repository import DocumentRepository
from app.ingestion.indexer import DocumentIndexer
from app.retrieval.embeddings import EmbeddingModel

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".html", ".htm", ".txt", ".md"}


def main():
    parser = argparse.ArgumentParser(description="Index or update the document knowledge base.")
    parser.add_argument("--remove-missing", action="store_true", help="Delete indexed records whose original files no longer exist.")
    args = parser.parse_args()

    documents_dir = Path(settings.DOCUMENTS_DIR).resolve()
    documents_dir.mkdir(parents=True, exist_ok=True)
    files = sorted(path for path in documents_dir.rglob("*") if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS)
    if not files:
        print(f"No supported documents found in {documents_dir}")

    embedding_model = EmbeddingModel()
    db = SessionLocal()
    indexed = skipped = failed = 0
    try:
        indexer = DocumentIndexer(db, embedding_model)
        for file_path in files:
            print(f"\nProcessing: {file_path.name}")
            try:
                result = indexer.index_file(file_path)
                print(f"Status: {result['status']}")
                if result["status"] == "indexed":
                    indexed += 1
                    print(f"Chunks: {result['chunks']}")
                else:
                    skipped += 1
            except Exception as error:
                failed += 1
                print(f"Failed: {error}")

        if args.remove_missing:
            repository = DocumentRepository(db)
            for item in repository.list_documents():
                document = item["document"]
                if not Path(document.source_path).exists():
                    repository.delete_document(document)
            db.commit()
    finally:
        db.close()

    print("\n========== INDEXING SUMMARY ==========")
    print(f"Indexed: {indexed} | Skipped: {skipped} | Failed: {failed}")
    print("======================================")


if __name__ == "__main__":
    main()


from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.database.models import Chunk, Document
from app.retrieval.embeddings import EmbeddingModel


class Retriever:
    def __init__(
        self,
        db: Session,
        embedding_model: EmbeddingModel,
    ):
        self.db = db
        self.embedding_model = embedding_model

    def search(
        self,
        query: str,
        top_k: int = 5,
        candidate_multiplier: int = 4,
        rrf_k: int = 60,
    ) -> list[dict]:

        if not query or not query.strip():
            raise ValueError("Query cannot be empty.")

        if top_k < 1:
            raise ValueError("top_k must be at least 1.")

        if candidate_multiplier < 1:
            raise ValueError("candidate_multiplier must be at least 1.")

        query = query.strip()
        candidate_limit = max(top_k * candidate_multiplier, 20)

        query_vector = self.embedding_model.embed_query(query)

        distance = Chunk.embedding.cosine_distance(query_vector)

        semantic_statement = (
            select(Chunk, distance.label("distance"))
            .join(Document, Chunk.document_id == Document.id)
            .where(Document.status == "indexed")
            .order_by(distance)
            .limit(candidate_limit)
        )

        semantic_results = self.db.execute(
            semantic_statement
        ).all()

        candidates = {}

        for rank, (chunk, cosine_distance) in enumerate(
            semantic_results, start=1
        ):
            candidates[chunk.id] = {
                "chunk": chunk,
                "distance": float(cosine_distance),
                "semantic_rank": rank,
                "keyword_rank": None,
                "rrf_score": 1.0 / (rrf_k + rank),
            }

        search_vector = func.to_tsvector(
            "english",
            Chunk.content,
        )

        import re

        terms = re.findall(r"[a-zA-Z0-9]+", query.lower())
        
        search_query_text = " | ".join(terms)
        
        search_query = func.to_tsquery("english", search_query_text)

        keyword_score = func.ts_rank_cd(
            search_vector,
            search_query,
        )

        keyword_statement = (
            select(Chunk, keyword_score.label("keyword_score"))
            .join(Document, Chunk.document_id == Document.id)
            .where(
                Document.status == "indexed",
                search_vector.op("@@")(search_query),
            )
            .order_by(keyword_score.desc())
            .limit(candidate_limit)
        )

        keyword_results = self.db.execute(
            keyword_statement
        ).all()

        for rank, (chunk, score) in enumerate(
            keyword_results, start=1
        ):
            if chunk.id not in candidates:
                candidates[chunk.id] = {
                    "chunk": chunk,
                    "distance": None,
                    "semantic_rank": None,
                    "keyword_rank": rank,
                    "rrf_score": 0.0,
                }
            else:
                candidates[chunk.id]["keyword_rank"] = rank

            candidates[chunk.id]["rrf_score"] += (
                1.0 / (rrf_k + rank)
            )

            candidates[chunk.id]["keyword_score"] = float(score)

        ranked_candidates = sorted(
            candidates.values(),
            key=lambda item: item["rrf_score"],
            reverse=True,
        )

        results = []

        for item in ranked_candidates[:top_k]:
            chunk = item["chunk"]
            distance = item["distance"]

            results.append({
                "chunk_id": chunk.id,
                "document_id": str(chunk.document_id),
                "content": chunk.content,
                "source": chunk.document.filename,
                "page_number": chunk.page_number,
                "chunk_index": chunk.chunk_index,

                "distance": distance,
                "similarity": (
                    1.0 - distance if distance is not None else None
                ),

                "semantic_rank": item["semantic_rank"],
                "keyword_rank": item["keyword_rank"],
                "keyword_score": item.get("keyword_score"),
                "rrf_score": item["rrf_score"],
            })

        return results

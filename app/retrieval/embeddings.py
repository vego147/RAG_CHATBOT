
import numpy as np
from fastembed import TextEmbedding


class EmbeddingModel:
    MODEL_NAME = "BAAI/bge-small-en-v1.5"
    DIMENSIONS = 384

    def __init__(self, batch_size: int = 16):

        self.batch_size = batch_size

        print(f"Loading model: {self.MODEL_NAME}")

        self.model = TextEmbedding(
            model_name=self.MODEL_NAME
        )

        print("Embedding model loaded.")

    @staticmethod
    def normalize(vectors: np.ndarray) -> np.ndarray:

        vectors = np.asarray(
            vectors,
            dtype=np.float32
        )

        if vectors.ndim != 2:
            raise ValueError("Expected 2D vectors")

        if not np.isfinite(vectors).all():
            raise ValueError("Invalid embedding values")

        norms = np.linalg.norm(
            vectors,
            axis=1,
            keepdims=True
        )

        if np.any(norms == 0):
            raise ValueError("Zero-length embedding")

        return vectors / norms

    def embed_documents(
        self,
        texts: list[str]
    ) -> np.ndarray:

        if not texts:
            return np.empty(
                (0, self.DIMENSIONS),
                dtype=np.float32
            )

        if any(not isinstance(t, str) or not t.strip()
               for t in texts):
            raise ValueError("Documents cannot be empty")

        embeddings = list(
            self.model.embed(
                texts,
                batch_size=self.batch_size
            )
        )

        vectors = np.asarray(
            embeddings,
            dtype=np.float32
        )

        if vectors.shape != (
            len(texts),
            self.DIMENSIONS
        ):
            raise RuntimeError(
                f"Unexpected embedding shape: {vectors.shape}"
            )

        return self.normalize(vectors)

    def embed_query(self, query: str) -> np.ndarray:

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Query cannot be empty")

        embeddings = list(
            self.model.query_embed(query.strip())
        )

        vectors = np.asarray(
            embeddings,
            dtype=np.float32
        )

        if vectors.shape != (1, self.DIMENSIONS):
            raise RuntimeError(
                f"Unexpected query shape: {vectors.shape}"
            )

        return self.normalize(vectors)[0]

    def get_dimensions(self) -> int:
        return self.DIMENSIONS


# import numpy as np

# model = EmbeddingModel()

# documents = [
#     "Customers can request a refund within 30 days.",
#     "Orders are shipped within five business days."
# ]

# query = "எனக்கு பணத்தை திரும்ப பெற முடியுமா?"

# doc_vectors = model.embed_documents(documents)
# query_vector = model.embed_query(query)

# similarities = doc_vectors @ query_vector

# print("Similarities:", similarities)
# print("Best matching document:", np.argmax(similarities))
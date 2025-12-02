"""
Vector store management for embeddings.
"""
from typing import List, Optional
from django.conf import settings
from sentence_transformers import SentenceTransformer
import numpy as np
import logging

logger = logging.getLogger(__name__)


class VectorStoreManager:
    """
    Manager for vector embeddings using pgvector.
    """

    def __init__(self):
        self.model = SentenceTransformer(settings.EMBEDDING_MODEL)
        self.dimension = settings.EMBEDDING_DIMENSION

    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for a piece of text.
        """
        try:
            embedding = self.model.encode(text, convert_to_numpy=True)
            return embedding.tolist()
        except Exception as e:
            logger.error(f"Error generating embedding: {str(e)}")
            raise

    def search_similar_chunks(
        self,
        topic_id: int,
        query: str,
        top_k: int = 5,
        difficulty: Optional[str] = None
    ) -> List['DocumentChunk']:
        """
        Search for similar chunks in a topic using cosine similarity.
        """
        from ai.models import DocumentChunk

        try:
            # Generate query embedding
            query_embedding = self.generate_embedding(query)

            # Use pgvector's cosine distance operator
            # Note: <=> is cosine distance, <#> is negative inner product, <-> is L2 distance
            chunks = DocumentChunk.objects.filter(
                topic_id=topic_id
            ).order_by(
                DocumentChunk.embedding.cosine_distance(query_embedding)
            )[:top_k]

            return list(chunks)

        except Exception as e:
            logger.error(f"Error searching similar chunks: {str(e)}")
            raise

    def get_chunks_for_context(
        self,
        topic_id: int,
        query: str,
        difficulty: str = 'MEDIUM',
        history: Optional[List] = None
    ) -> str:
        """
        Get relevant chunks formatted as context for LLM.
        """
        # Build query from history if provided
        if history and len(history) > 0:
            recent_questions = [item.get('question', '') for item in history[-3:]]
            query = f"{query} Related to: {' '.join(recent_questions)}"

        chunks = self.search_similar_chunks(topic_id, query, top_k=settings.VECTOR_TOP_K)

        if not chunks:
            return ""

        # Format chunks as context
        context_parts = []
        for idx, chunk in enumerate(chunks, 1):
            context_parts.append(f"[Context {idx}]\n{chunk.text}")

        return "\n\n".join(context_parts)

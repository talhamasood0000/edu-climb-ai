"""
Models for AI and vector storage.
"""
from django.db import models
from pgvector.django import VectorField
from core.models import Topic
from ingest.models import Document


class DocumentChunk(models.Model):
    """
    A chunk of text from a document with its embedding.
    """
    document = models.ForeignKey(
        Document,
        on_delete=models.CASCADE,
        related_name='chunks'
    )
    topic = models.ForeignKey(
        Topic,
        on_delete=models.CASCADE,
        related_name='chunks'
    )
    text = models.TextField()
    chunk_index = models.IntegerField()
    embedding = VectorField(dimensions=384)  # Default for all-MiniLM-L6-v2
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'document_chunks'
        ordering = ['document', 'chunk_index']
        indexes = [
            models.Index(fields=['document']),
            models.Index(fields=['topic']),
            models.Index(fields=['chunk_index']),
        ]

    def __str__(self):
        return f"Chunk {self.chunk_index} of {self.document.title}"

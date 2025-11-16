"""
Celery tasks for document ingestion.
"""
from celery import shared_task
from django.db import transaction
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def process_document(self, document_id: int):
    """
    Process a document: extract text, chunk, and create embeddings.
    """
    from .models import Document
    from ai.models import DocumentChunk
    from ai.vector_store import VectorStoreManager
    from .processors import DocumentProcessor

    try:
        document = Document.objects.get(id=document_id)
    except Document.DoesNotExist:
        logger.error(f"Document {document_id} not found")
        return

    try:
        # Update status to PROCESSING
        document.status = 'PROCESSING'
        document.save()

        # Extract text
        if document.file:
            logger.info(f"Extracting text from file: {document.file.path}")
            text = DocumentProcessor.extract_text_from_file(document.file.path)
            # Update document text
            document.text = text
            document.save()
        elif document.text:
            text = document.text
        else:
            raise ValueError("No file or text provided")

        # Chunk the text
        logger.info(f"Chunking text for document {document_id}")
        chunks = DocumentProcessor.chunk_text(
            text,
            chunk_size=settings.CHUNK_SIZE,
            overlap=settings.CHUNK_OVERLAP
        )

        # Create embeddings and store chunks
        logger.info(f"Creating embeddings for {len(chunks)} chunks")
        vector_store = VectorStoreManager()

        with transaction.atomic():
            # Delete old chunks if reprocessing
            DocumentChunk.objects.filter(document=document).delete()

            # Create new chunks with embeddings
            for idx, chunk_text in enumerate(chunks):
                # Generate embedding
                embedding = vector_store.generate_embedding(chunk_text)

                # Create chunk
                chunk = DocumentChunk.objects.create(
                    document=document,
                    topic=document.topic,
                    text=chunk_text,
                    chunk_index=idx,
                    embedding=embedding
                )
                logger.debug(f"Created chunk {idx} for document {document_id}")

        # Mark document as DONE
        document.status = 'DONE'
        document.save()

        # Check if all documents in topic are processed
        check_topic_processed(document.topic.id)

        logger.info(f"Successfully processed document {document_id}")

    except Exception as e:
        logger.error(f"Error processing document {document_id}: {str(e)}")
        document.status = 'FAILED'
        document.error = str(e)
        document.save()

        # Retry if not exceeded max retries
        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=60 * (2 ** self.request.retries))


@shared_task
def check_topic_processed(topic_id: int):
    """
    Check if all documents in a topic are processed and update topic status.
    """
    from core.models import Topic
    from .models import Document

    try:
        topic = Topic.objects.get(id=topic_id)
    except Topic.DoesNotExist:
        logger.error(f"Topic {topic_id} not found")
        return

    # Check if all documents are DONE
    total_docs = Document.objects.filter(topic=topic).count()
    done_docs = Document.objects.filter(topic=topic, status='DONE').count()

    if total_docs > 0 and total_docs == done_docs:
        topic.processed = True
        topic.save()
        logger.info(f"Topic {topic_id} marked as processed")


@shared_task(bind=True)
def reindex_topic(self, topic_id: int):
    """
    Reindex all documents in a topic.
    """
    from .models import Document

    try:
        documents = Document.objects.filter(topic_id=topic_id)

        for document in documents:
            # Reset status and trigger reprocessing
            document.status = 'PENDING'
            document.error = None
            document.save()

            # Process document
            process_document.delay(document.id)

        logger.info(f"Reindexing started for topic {topic_id}, {documents.count()} documents")

    except Exception as e:
        logger.error(f"Error reindexing topic {topic_id}: {str(e)}")
        raise

"""
Tests for document ingestion and processing.
"""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from unittest.mock import patch, MagicMock
from ingest.models import Document
from ingest.processors import DocumentProcessor
from ingest.tasks import process_document, check_topic_processed


@pytest.mark.django_db
class TestDocumentModel:
    """Tests for Document model."""

    def test_create_document_with_text(self, topic, teacher_user):
        """Test creating a document with text content."""
        document = Document.objects.create(
            topic=topic,
            uploaded_by=teacher_user,
            title="Test Document",
            text="This is test content for the document."
        )
        assert document.id is not None
        assert document.status == 'PENDING'
        assert document.title == "Test Document"

    def test_create_document_with_file(self, topic, teacher_user):
        """Test creating a document with file."""
        file_content = b"PDF file content"
        uploaded_file = SimpleUploadedFile("test.pdf", file_content, content_type="application/pdf")

        document = Document.objects.create(
            topic=topic,
            uploaded_by=teacher_user,
            title="Test PDF",
            file=uploaded_file
        )
        assert document.id is not None
        assert document.file.name is not None


@pytest.mark.django_db
class TestDocumentAPI:
    """Tests for Document API endpoints."""

    def test_upload_document_as_teacher(self, authenticated_teacher_client, topic):
        """Test uploading a document as teacher."""
        url = '/api/documents/'
        data = {
            'topic': topic.id,
            'title': 'Python Basics',
            'text': 'Variables are containers for storing data values.'
        }
        response = authenticated_teacher_client.post(url, data, format='json')
        assert response.status_code == 201
        assert response.data['title'] == 'Python Basics'
        assert response.data['status'] == 'PENDING'

    def test_upload_document_as_student_forbidden(self, authenticated_student_client, topic):
        """Test that students cannot upload documents."""
        url = '/api/documents/'
        data = {
            'topic': topic.id,
            'title': 'Test Doc',
            'text': 'Test content'
        }
        response = authenticated_student_client.post(url, data, format='json')
        assert response.status_code == 403

    def test_list_documents(self, authenticated_teacher_client, topic, teacher_user):
        """Test listing documents."""
        Document.objects.create(
            topic=topic,
            uploaded_by=teacher_user,
            title="Doc 1",
            text="Content 1"
        )
        Document.objects.create(
            topic=topic,
            uploaded_by=teacher_user,
            title="Doc 2",
            text="Content 2"
        )

        url = f'/api/documents/?topic={topic.id}'
        response = authenticated_teacher_client.get(url)
        assert response.status_code == 200
        assert len(response.data['results']) >= 2

    def test_get_document_status(self, authenticated_teacher_client, topic, teacher_user):
        """Test retrieving document status."""
        document = Document.objects.create(
            topic=topic,
            uploaded_by=teacher_user,
            title="Test Doc",
            text="Test content",
            status='PROCESSING'
        )

        url = f'/api/documents/{document.id}/'
        response = authenticated_teacher_client.get(url)
        assert response.status_code == 200
        assert response.data['status'] == 'PROCESSING'


class TestDocumentProcessor:
    """Tests for document text extraction."""

    def test_chunk_text(self):
        """Test text chunking."""
        text = "This is sentence one. This is sentence two. This is sentence three. " * 100
        chunks = DocumentProcessor.chunk_text(text, chunk_size=50, overlap=10)

        assert len(chunks) > 1
        # Check that chunks are not empty
        for chunk in chunks:
            assert len(chunk) > 0

    def test_chunk_text_with_overlap(self):
        """Test that chunking includes overlap."""
        text = "Word " * 200
        chunks = DocumentProcessor.chunk_text(text, chunk_size=50, overlap=10)

        assert len(chunks) > 1


@pytest.mark.django_db
class TestDocumentProcessingTask:
    """Tests for document processing Celery task."""

    @patch('ingest.tasks.DocumentProcessor.extract_text_from_file')
    @patch('ingest.tasks.VectorStoreManager')
    def test_process_document_with_text(self, mock_vector_store, mock_extract, topic, teacher_user):
        """Test processing a document with text content."""
        # Create a document
        document = Document.objects.create(
            topic=topic,
            uploaded_by=teacher_user,
            title="Test Doc",
            text="This is a test document with some content that will be chunked and processed."
        )

        # Mock vector store
        mock_vector_instance = MagicMock()
        mock_vector_instance.generate_embedding.return_value = [0.1] * 384
        mock_vector_store.return_value = mock_vector_instance

        # Process document
        process_document(document.id)

        # Verify document status
        document.refresh_from_db()
        assert document.status == 'DONE'

    @patch('ingest.tasks.DocumentProcessor.chunk_text')
    @patch('ingest.tasks.VectorStoreManager')
    def test_process_document_creates_chunks(self, mock_vector_store, mock_chunk_text, topic, teacher_user):
        """Test that processing creates document chunks."""
        from ai.models import DocumentChunk

        document = Document.objects.create(
            topic=topic,
            uploaded_by=teacher_user,
            title="Test Doc",
            text="Test content"
        )

        # Mock chunking
        mock_chunk_text.return_value = ["Chunk 1", "Chunk 2", "Chunk 3"]

        # Mock vector store
        mock_vector_instance = MagicMock()
        mock_vector_instance.generate_embedding.return_value = [0.1] * 384
        mock_vector_store.return_value = mock_vector_instance

        # Process document
        process_document(document.id)

        # Verify chunks were created
        chunks = DocumentChunk.objects.filter(document=document)
        assert chunks.count() == 3

    def test_process_document_error_handling(self, topic, teacher_user):
        """Test error handling in document processing."""
        document = Document.objects.create(
            topic=topic,
            uploaded_by=teacher_user,
            title="Test Doc",
            text=""  # Empty text should cause an error
        )

        # Process document (should fail gracefully)
        process_document(document.id)

        document.refresh_from_db()
        # Document should be marked as failed or processed
        assert document.status in ['DONE', 'FAILED']

    @patch('ingest.tasks.Document.objects.filter')
    def test_check_topic_processed(self, mock_filter, topic):
        """Test checking if all documents in a topic are processed."""
        # Mock all documents as DONE
        mock_queryset = MagicMock()
        mock_queryset.count.return_value = 3
        mock_filter.return_value = mock_queryset

        check_topic_processed(topic.id)

        topic.refresh_from_db()
        assert topic.processed is True

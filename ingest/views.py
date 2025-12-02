"""
Views for document ingestion.
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q

from .models import Document
from .serializers import DocumentSerializer
from core.permissions import IsTeacher
from .tasks import process_document


class DocumentViewSet(viewsets.ModelViewSet):
    """
    API endpoint for managing documents.
    """
    queryset = Document.objects.all()
    serializer_class = DocumentSerializer
    permission_classes = [IsAuthenticated, IsTeacher]

    def get_queryset(self):
        queryset = super().get_queryset()
        # Filter by topic if provided
        topic_id = self.request.query_params.get('topic', None)
        if topic_id:
            queryset = queryset.filter(topic_id=topic_id)
        return queryset

    def perform_create(self, serializer):
        """
        Create a document and trigger processing.
        """
        document = serializer.save(uploaded_by=self.request.user)

        # Trigger async processing
        process_document.delay(document.id)

    @action(detail=True, methods=['post'])
    def reprocess(self, request, pk=None):
        """
        Trigger reprocessing of a document.
        """
        document = self.get_object()

        if document.status == 'PROCESSING':
            return Response(
                {'error': 'Document is already being processed.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Reset status and trigger processing
        document.status = 'PENDING'
        document.error = None
        document.save()

        process_document.delay(document.id)

        return Response({
            'message': 'Document reprocessing started',
            'document_id': document.id
        })

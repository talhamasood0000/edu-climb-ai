"""
Serializers for ingest models.
"""
from rest_framework import serializers
from .models import Document
from core.serializers import UserSerializer


class DocumentSerializer(serializers.ModelSerializer):
    """
    Serializer for Document model.
    """
    uploaded_by = UserSerializer(read_only=True)
    topic_title = serializers.CharField(source='topic.title', read_only=True)

    class Meta:
        model = Document
        fields = (
            'id', 'topic', 'topic_title', 'uploaded_by', 'title',
            'file', 'text', 'status', 'error', 'created_at', 'updated_at'
        )
        read_only_fields = ('id', 'status', 'error', 'created_at', 'updated_at')

    def validate(self, attrs):
        """
        Validate that either file or text is provided.
        """
        if not attrs.get('file') and not attrs.get('text'):
            raise serializers.ValidationError(
                'Either file or text must be provided.'
            )
        return attrs

"""
Admin configuration for AI models.
"""
from django.contrib import admin
from .models import DocumentChunk


@admin.register(DocumentChunk)
class DocumentChunkAdmin(admin.ModelAdmin):
    list_display = ('id', 'document', 'topic', 'chunk_index', 'created_at')
    list_filter = ('topic', 'created_at')
    search_fields = ('text', 'document__title')
    readonly_fields = ('created_at',)

    def get_readonly_fields(self, request, obj=None):
        if obj:  # Editing an existing object
            return self.readonly_fields + ('document', 'topic', 'embedding')
        return self.readonly_fields

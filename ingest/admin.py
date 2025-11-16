"""
Admin configuration for ingest models.
"""
from django.contrib import admin
from .models import Document


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ('title', 'topic', 'uploaded_by', 'status', 'created_at')
    list_filter = ('status', 'created_at', 'topic')
    search_fields = ('title', 'text')
    readonly_fields = ('created_at', 'updated_at')

    def get_readonly_fields(self, request, obj=None):
        if obj:  # Editing an existing object
            return self.readonly_fields + ('topic', 'uploaded_by')
        return self.readonly_fields

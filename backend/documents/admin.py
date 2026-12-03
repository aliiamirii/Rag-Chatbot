from django.contrib import admin

from documents.models import Document


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ["original_name", "file_type", "status", "chunk_count", "created_at"]
    list_filter = ["file_type", "status"]
    search_fields = ["original_name"]

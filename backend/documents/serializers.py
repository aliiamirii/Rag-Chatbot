from rest_framework import serializers

from documents.models import Document


class DocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = [
            "id",
            "original_name",
            "file_type",
            "size_bytes",
            "status",
            "error_message",
            "page_count",
            "chunk_count",
            "created_at",
        ]
        read_only_fields = fields

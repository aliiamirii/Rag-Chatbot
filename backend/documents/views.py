from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.parsers import MultiPartParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from documents import services
from documents.models import Document
from documents.serializers import DocumentSerializer
from documents.validators import UploadRejected
from rag.parsers import file_types


class Conflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "Conflict."


def _type_param(value: str | None) -> str | None:
    if not value:
        return None
    if value not in file_types():
        raise ValidationError(f"Unknown type '{value}'. Use one of: {', '.join(file_types())}.")
    return value


class DocumentListCreateView(APIView):
    parser_classes = [MultiPartParser]

    def get(self, request: Request) -> Response:
        services.resume_pending_ingestion()
        documents = Document.objects.all()
        if file_type := _type_param(request.query_params.get("type")):
            documents = documents.filter(file_type=file_type)
        return Response(DocumentSerializer(documents, many=True).data)

    def post(self, request: Request) -> Response:
        expected_type = _type_param(request.data.get("type") or request.query_params.get("type"))
        files = request.FILES.getlist("file") + request.FILES.getlist("files")
        try:
            documents = services.create_documents(files, expected_type)
        except UploadRejected as exc:
            raise ValidationError(str(exc)) from exc
        except services.DuplicateDocument as exc:
            raise Conflict(str(exc)) from exc
        # Re-read so the response reflects status changes made by a fast/sync job.
        fresh = Document.objects.filter(pk__in=[d.pk for d in documents])
        return Response(DocumentSerializer(fresh, many=True).data, status=status.HTTP_201_CREATED)


class DocumentDetailView(APIView):
    def get(self, request: Request, pk: str) -> Response:
        return Response(DocumentSerializer(get_object_or_404(Document, pk=pk)).data)

    def delete(self, request: Request, pk: str) -> Response:
        services.delete_document(get_object_or_404(Document, pk=pk))
        return Response(status=status.HTTP_204_NO_CONTENT)

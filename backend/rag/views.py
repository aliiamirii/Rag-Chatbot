from dataclasses import asdict

from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from rag.ollama_client import check_health


class HealthView(APIView):
    def get(self, request: Request) -> Response:
        report = check_health()
        return Response({**asdict(report), "ok": report.ok})

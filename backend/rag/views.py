from collections.abc import Callable, Iterator
from dataclasses import asdict

from django.core.handlers.asgi import ASGIRequest
from django.http import StreamingHttpResponse
from rest_framework import serializers
from rest_framework.negotiation import DefaultContentNegotiation
from rest_framework.renderers import BaseRenderer
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from rag.chat import ChatEvent, answer_stream
from rag.ollama_client import check_health
from rag.sse import async_stream, sync_stream


class HealthView(APIView):
    def get(self, request: Request) -> Response:
        report = check_health()
        return Response({**asdict(report), "ok": report.ok})


class HistoryItemSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=["user", "assistant"])
    content = serializers.CharField(allow_blank=True, trim_whitespace=False, max_length=20_000)


class ChatRequestSerializer(serializers.Serializer):
    message = serializers.CharField(max_length=4_000)
    history = HistoryItemSerializer(many=True, required=False, default=list)


class JsonErrorsNegotiation(DefaultContentNegotiation):
    """Ignore `Accept`: the success body is an SSE stream built by hand, and
    validation errors are always JSON. DRF would otherwise answer 406 to a
    browser sending `Accept: text/event-stream`."""

    def select_renderer(
        self, request: Request, renderers: list[BaseRenderer], format_suffix: str | None = None
    ) -> tuple[BaseRenderer, str]:
        return renderers[0], renderers[0].media_type


class ChatView(APIView):
    """POST {message, history} -> text/event-stream of token/sources/done/error events."""

    content_negotiation_class = JsonErrorsNegotiation

    def post(self, request: Request) -> StreamingHttpResponse:
        payload = ChatRequestSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        message = payload.validated_data["message"]
        history = payload.validated_data["history"]

        def make_events(should_stop: Callable[[], bool]) -> Iterator[ChatEvent]:
            return answer_stream(message, history, should_stop=should_stop)

        # Under ASGI Django must get an async iterator to stream; under WSGI a sync one.
        is_asgi = isinstance(request._request, ASGIRequest)
        body = async_stream(make_events) if is_asgi else sync_stream(make_events)
        response = StreamingHttpResponse(body, content_type="text/event-stream; charset=utf-8")
        response["Cache-Control"] = "no-cache"
        response["X-Accel-Buffering"] = "no"  # disable buffering in nginx-like proxies
        return response

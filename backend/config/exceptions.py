"""Make every API error use the same `{"detail": "..."}` shape."""

from typing import Any

from rest_framework.response import Response
from rest_framework.views import exception_handler


def _flatten(data: Any) -> str:
    if isinstance(data, dict):
        if "detail" in data and len(data) == 1:
            return _flatten(data["detail"])
        return "; ".join(
            f"{key}: {_flatten(value)}" if key != "non_field_errors" else _flatten(value)
            for key, value in data.items()
        )
    if isinstance(data, list):
        return " ".join(_flatten(item) for item in data)
    return str(data)


def api_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    response = exception_handler(exc, context)
    if response is not None:
        response.data = {"detail": _flatten(response.data)}
    return response

"""Middleware and serializer utilities enforcing Responsible AI non-proof disclaimers."""

from __future__ import annotations

import json
from typing import Any, Callable

from django.http import HttpRequest, HttpResponse

from apps.analysis.xai.narrative import RESPONSIBLE_NON_PROOF_DISCLAIMER

PREDICTION_PATH_SNIPPETS: tuple[str, ...] = (
    "/api/v1/jobs/analyze/",
    "/api/v1/analysis/scam-typology/",
    "/api/v1/analysis/score/",
    "/api/v1/security/url-check/",
    "/report/",
    "/risk/",
)


def is_prediction_response_path(path: str) -> bool:
    """Return True if request path corresponds to a risk prediction or XAI report endpoint."""
    return any(snippet in path for snippet in PREDICTION_PATH_SNIPPETS)


class ResponsibleAIDisclaimerMiddleware:
    """Guarantees every 2xx prediction JSON/PDF response carries non-definitive disclaimer metadata."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        response = self.get_response(request)
        if not (200 <= response.status_code < 300):
            return response
        if not is_prediction_response_path(request.path):
            return response

        response["X-JobGuard-Disclaimer"] = RESPONSIBLE_NON_PROOF_DISCLAIMER
        content_type = response.get("Content-Type", "")
        if "application/json" in content_type and getattr(response, "content", None):
            try:
                payload: Any = json.loads(response.content.decode("utf-8"))
                if isinstance(payload, dict) and not payload.get("disclaimer"):
                    payload["disclaimer"] = RESPONSIBLE_NON_PROOF_DISCLAIMER
                    encoded = json.dumps(payload).encode("utf-8")
                    response.content = encoded
                    if response.has_header("Content-Length"):
                        response["Content-Length"] = str(len(encoded))
            except (ValueError, UnicodeDecodeError):
                pass
        return response

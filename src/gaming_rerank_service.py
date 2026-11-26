"""Rerank a game backend search response with a small typed service boundary."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any, Callable, Mapping, Sequence
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class SearchRequest:
    query: str
    candidates: tuple[str, ...]
    top_k: int = 5


@dataclass(frozen=True)
class RankedResult:
    text: str
    score: float


class InfraiError(RuntimeError):
    """A business response returned by the API envelope."""

    def __init__(self, code: str, detail: Mapping[str, Any], status: int):
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


def _decode_envelope(body: bytes, status: int) -> Mapping[str, Any]:
    envelope = json.loads(body.decode("utf-8"))
    if not envelope.get("ok"):
        error = envelope.get("error") or {}
        raise InfraiError(str(error.get("code", "REQUEST_REJECTED")), error, status)
    return envelope


def _retry_after(headers: Mapping[str, str]) -> float:
    value = headers.get("Retry-After")
    try:
        return max(0.0, float(value)) if value else 0.0
    except ValueError:
        return 0.0


def rerank_with_infrai(
    request: SearchRequest,
    *,
    opener: Callable[..., Any] = urlopen,
    sleep: Callable[[float], None] = time.sleep,
    retries: int = 3,
) -> list[RankedResult]:
    """Call the rerank endpoint and return the visible ordering decision."""
    key = os.environ["INFRAI_API_KEY"]
    payload = json.dumps({
        "query": request.query,
        "candidates": list(request.candidates),
        "top_k": request.top_k,
        "model": "auto",
        "vendor": "cohere",
    }).encode("utf-8")
    http_request = Request(
        "https://api.infrai.cc/v1/ai/rerank",
        data=payload,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    for attempt in range(retries + 1):
        try:
            with opener(http_request) as response:
                envelope = _decode_envelope(response.read(), response.status)
                rows = envelope.get("data", {}).get("results", [])
                return [
                    RankedResult(str(row["text"]), float(row["score"]))
                    for row in rows
                ]
        except HTTPError as error:
            try:
                _decode_envelope(error.read(), error.code)
            except InfraiError:
                if error.code != 429 or attempt == retries:
                    raise
            delay = _retry_after(error.headers) or 2**attempt
            sleep(delay)
        except URLError:
            raise
    raise RuntimeError("rerank attempts exhausted")


def rerank_search(request: SearchRequest) -> list[RankedResult]:
    """Application-shaped entry point used by the route and demo script."""
    if not request.query.strip() or not request.candidates:
        return []
    return rerank_with_infrai(request)


def parse_search_request(body: Mapping[str, Any]) -> SearchRequest:
    """Turn a JSON-like route body into the service's typed request."""
    candidates = tuple(str(item) for item in body.get("candidates", []))
    return SearchRequest(
        query=str(body.get("query", "")),
        candidates=candidates,
        top_k=int(body.get("top_k", 5)),
    )


if __name__ == "__main__":
    sample = SearchRequest(
        query="players looking for a live tournament skin",
        candidates=(
            "A cosmetic skin from last season's tournament.",
            "A moderation queue item awaiting review.",
            "A live tournament skin with an active event tag.",
        ),
        top_k=2,
    )
    for item in rerank_search(sample):
        print(json.dumps({"text": item.text, "score": item.score}))

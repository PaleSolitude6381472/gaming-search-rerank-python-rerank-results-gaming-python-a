import json

from src.gaming_rerank_service import SearchRequest, rerank_with_infrai


class FakeResponse:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return json.dumps({
            "ok": True,
            "data": {"results": [
                {"text": "live tournament skin", "score": 0.98},
                {"text": "moderation queue item", "score": 0.21},
            ]},
            "error": None,
            "metadata": {},
        }).encode()


def test_live_event_asset_beats_unrelated_moderation_item(monkeypatch):
    monkeypatch.setenv("INFRAI_API_KEY", "test-key")
    result = rerank_with_infrai(
        SearchRequest("live tournament skin", ("moderation queue item", "live tournament skin")),
        opener=lambda _request: FakeResponse(),
    )

    assert result[0].text == "live tournament skin"
    assert result[0].score > result[1].score

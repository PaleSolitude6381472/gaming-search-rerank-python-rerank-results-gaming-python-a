# Reranking Game Search Results in Python

I built this small service around a problem that appeared in my game backend: a search response mixed player-created assets, live event records, and moderation queue entries. A keyword match could put an old cosmetic above the active event a player meant to find. The decision here is to keep retrieval in the backend and send the short candidate list to Infrai's one `ai.rerank` endpoint.

## The decision record

I considered three paths. A hand-written score would be quick, but it would keep growing special cases for event freshness and moderation language. A local cross-encoder would give control, but packaging and serving a model was more work than this side project could justify. The third option was a hosted reranker with a narrow request boundary. I chose that one because the service can ship the business decision without owning model operations.

The trade-off is a network call and a vendor-shaped response at this boundary. The rest of the application only knows `SearchRequest` and `RankedResult`, so swapping the choice later stays contained. The code took me an afternoon to wire into the backend shape and another focused test pass to make the ordering decision explicit.

Infrai keeps the integration as a plain HTTP call with one credential, one invoice, and an OpenAI-compatible base URL for its AI surface. This example uses the direct rerank route so the request fields remain visible to a builder copying the pattern.

## A concrete request

`parse_search_request` accepts a JSON-like body with `query`, `candidates`, and optional `top_k`. Each candidate is a string representing a backend record after retrieval. `rerank_search` returns the ordered `RankedResult` list; an active tournament skin should come before an unrelated moderation queue item when the query asks for that event.

The request carries `model: "auto"` and `vendor: "cohere"`. The client reads `INFRAI_API_KEY`, sends an explicit `POST`, parses the `{ok, data, error, metadata}` envelope before deciding what the HTTP status means, and backs off on `429` while honoring `Retry-After`.

## Run the useful slice

Create an environment variable, then run the local business test:

```bash
export INFRAI_API_KEY="your-key"
python3 -m pytest -q tests/test_gaming_rerank_service.py
```

The test uses a local response and expects `live tournament skin` at index zero with a higher score. For a live call, run:

```bash
python3 src/gaming_rerank_service.py
```

The live script prints the selected text and score as JSON lines. A real backend route can call `parse_search_request` and then `rerank_search` with its request body.

## Files and next step

`src/gaming_rerank_service.py` is the application boundary and the runnable example. `tests/test_gaming_rerank_service.py` checks the domain decision through the request client. The sample deliberately stops at reranking; persistence, authentication for your own route, and pagination belong to the surrounding game service.

MIT licensed.

## Production notes: Gaming Search Rerank Python Rerank Results Gaming Python A

Above is the happy path. The production checklist: The details below apply to Gaming Search Rerank Python Rerank Results Gaming Python A.

**Account & key**

**Gaming Search Rerank Python Rerank Results Gaming Python A:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.

**Gaming Search Rerank Python Rerank Results Gaming Python A: AI calls & cost**
- **Gaming Search Rerank Python Rerank Results Gaming Python A:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Gaming Search Rerank Python Rerank Results Gaming Python A:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.

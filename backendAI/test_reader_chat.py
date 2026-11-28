"""Exercise the reader's HTTP streaming contract with local evidence only."""

import asyncio
import json

import httpx

import main
from rag.embeddings import HashedFeatureEmbedder
from rag.engine import RAGEngine


def test_reader_stream_returns_page_evidence_and_refuses_future_pages(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setattr("rag.engine.get_default_embedder", HashedFeatureEmbedder)
    monkeypatch.setattr(main, "rag_engine", RAGEngine())
    request = {
        "message": "Which instrument did the traveler find?",
        "book_id": "fixture-edition",
        "book_title": "Fixture edition",
        "current_page": 2,
        "total_pages": 12,
        "current_page_text": "The traveler found a brass compass beneath the chart.",
        "enable_anti_spoiler": False,
    }

    async def exercise():
        transport = httpx.ASGITransport(app=main.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            answer = await client.post("/api/chat/stream", json=request)
            refusal = await client.post(
                "/api/chat/stream", json={**request, "message": "Summarize page 3"},
            )
        return answer, refusal

    def events(response):
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        return [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")]

    answer, refusal = asyncio.run(exercise())
    answer_events = events(answer)
    assert [event["type"] for event in answer_events] == ["token", "done"]
    assert "brass compass" in answer_events[0]["content"]
    assert answer_events[-1]["spoiler_guard_active"]
    assert answer_events[-1]["citations"][0]["page_number"] == 2

    refusal_events = events(refusal)
    assert [event["type"] for event in refusal_events] == ["escalation", "token", "done"]
    assert refusal_events[0]["requested_page"] == 3
    assert refusal_events[-1]["escalated"]
    assert refusal_events[-1]["citations"] == []

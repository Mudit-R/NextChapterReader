"""Verify the PDF corpus, the reader API, and the public MCP boundary."""

import hashlib
import json
from pathlib import Path

from fastapi.testclient import TestClient

from main import app


BACKEND = Path(__file__).resolve().parent
PROTOCOL = "2025-11-25"
HEADERS = {"Accept": "application/json, text/event-stream", "MCP-Protocol-Version": PROTOCOL}


def call_rpc(client, method, params):
    response = client.post("/mcp", headers=HEADERS, json={
        "jsonrpc": "2.0", "id": 1, "method": method, "params": params,
    })
    assert response.status_code == 200, response.text
    return response.json()["result"]


def test_corpus_matches_bundled_pdf_editions():
    corpus = json.loads((BACKEND / "study_corpus.json").read_text(encoding="utf-8"))
    for edition in corpus["editions"]:
        path = BACKEND.parent / "frontend" / "public" / "pdfs" / edition["pdf"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == edition["source_sha256"]
    assert sum(len(edition["pages"]) for edition in corpus["editions"]) == 504


def test_mcp_and_reader_share_page_scoped_evidence():
    with TestClient(app, base_url="http://localhost") as client:
        assert client.get("/health").json() == {"status": "ok", "study_editions": 3}
        initialized = call_rpc(client, "initialize", {
            "protocolVersion": PROTOCOL,
            "capabilities": {},
            "clientInfo": {"name": "NextChapter tests", "version": "1"},
        })
        assert initialized["serverInfo"]["name"] == "NextChapter Study Library"
        tools = call_rpc(client, "tools/list", {})["tools"]
        assert {tool["name"] for tool in tools} == {"list_books", "search_passages", "read_page"}
        assert all(tool["annotations"]["readOnlyHint"] for tool in tools)
        catalog = call_rpc(client, "tools/call", {"name": "list_books", "arguments": {}})
        assert catalog["structuredContent"] == client.get("/api/study/books").json()

        args = {"book_id": "alice", "query": "white rabbit", "through_page": 4}
        web = client.post("/api/study/search", json=args).json()
        mcp = call_rpc(client, "tools/call", {"name": "search_passages", "arguments": args})
        assert mcp["structuredContent"] == web
        assert [passage["page"] for passage in web["passages"]] == [4]
        assert web["passages"][0]["reader_url"].endswith("/demo/read/alice?page=4")
        assert "rabbit" in web["passages"][0]["excerpt"].casefold()

        page = call_rpc(client, "tools/call", {
            "name": "read_page", "arguments": {"book_id": "alice", "page": 4, "through_page": 4},
        })
        assert "rabbit" in page["structuredContent"]["text"].casefold()
        denied = call_rpc(client, "tools/call", {
            "name": "read_page", "arguments": {"book_id": "alice", "page": 12, "through_page": 4},
        })
        assert denied["isError"]
        assert client.get("/api/study/books/alice/pages/12?through_page=4").status_code == 422
        assert client.post("/api/study/search", json={**args, "book_id": "private-book"}).status_code == 404
        assert client.post("/api/study/search", json={**args, "limit": 9}).status_code == 422
        assert client.post("/api/study/search", json={**args, "query": "zzzzzzz"}).json()["passages"] == []

        blocked = client.post("/mcp", headers={**HEADERS, "Origin": "https://untrusted.example"}, json={
            "jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {},
        })
        assert blocked.status_code == 403

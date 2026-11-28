"""Regression checks for NextChapter's in-book retrieval and source metadata."""

import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from pydantic import ValidationError

from rag.embeddings import HashedFeatureEmbedder
from rag.engine import RAGEngine
from rag.models import IngestDocumentRequest, PageTextItem, RAGQueryRequest


def make_book(book_id, title, *texts):
    pages = [PageTextItem(page_number=index, text=text)
             for index, text in enumerate(texts, start=1)]
    return IngestDocumentRequest(book_id=book_id, book_title=title, pages=pages)


async def collect_stream(engine, request):
    return [event async for event in engine.stream_query(request)]


class RetrievalScopeTests(unittest.TestCase):
    def setUp(self):
        with patch.dict("os.environ", {"GROQ_API_KEY": ""}), patch(
            "rag.engine.get_default_embedder", return_value=HashedFeatureEmbedder()
        ):
            self.engine = RAGEngine()
        self.first_book = make_book(
            "atlas-a", "Atlas", "The brass weather dial was set at dawn.",
            "The winter compass was packed after the expedition.",
        )
        self.engine.ingest_document(self.first_book)
        self.engine.ingest_document(make_book(
            "atlas-b", "atlas", "The second edition recorded a glass weather dial."
        ))
        self.engine.ingest_document(make_book(
            "travel-notes", "atlas-a", "A blue compass sat by the railway."
        ))

    def enable_fake_providers(self):
        self.engine.api_key = "local-test-placeholder"
        self.engine._cached_model = "fixture-model"
        completion = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="Answer"))], usage=None
        )
        sync_create = Mock(return_value=completion)
        self.engine.groq_client = SimpleNamespace(
            chat=SimpleNamespace(completions=SimpleNamespace(create=sync_create))
        )

        async def fake_tokens():
            yield SimpleNamespace(
                choices=[SimpleNamespace(delta=SimpleNamespace(content="Answer"))]
            )

        def start_stream(**_):
            return fake_tokens()

        async_create = AsyncMock(side_effect=start_stream)
        self.engine.async_groq_client = SimpleNamespace(
            chat=SimpleNamespace(completions=SimpleNamespace(create=async_create))
        )
        return sync_create, async_create

    def test_raw_search_prefers_exact_ids_and_preserves_other_valid_modes(self):
        self.engine.ingest_document(make_book(
            "harbor-guide", "Harbor Guide", "The harbor signal was three chimes."
        ))
        exact = self.engine.search_chunks("compass", book_id="atlas-a", max_page=1)
        self.assertEqual([(result.book_id, result.page_number) for result in exact],
                         [("atlas-a", 1)])
        alias = self.engine.search_chunks("harbor signal", book_id="  HARBOR GUIDE ")
        self.assertEqual([result.book_id for result in alias], ["harbor-guide"])
        self.assertEqual(self.engine.search_chunks("weather dial", book_id="atlas"), [])

        global_results = self.engine.search_chunks("weather dial", top_k=20)
        self.assertEqual({result.book_id for result in global_results},
                         {"atlas-a", "atlas-b", "travel-notes", "harbor-guide"})

    def test_title_only_requests_resolve_unique_titles(self):
        response = self.engine.query(RAGQueryRequest(
            message="compass", book_title="  AtLaS-A ", current_page=1,
        ))
        self.assertEqual([citation.book_id for citation in response.citations], ["travel-notes"])

    def test_unresolved_book_scope_does_not_call_provider_in_guarded_mode(self):
        sync_create, async_create = self.enable_fake_providers()
        for scope in ({}, {"book_title": "Atlas"}, {"book_id": "missing", "book_title": "atlas-a"}):
            with self.subTest(scope=scope):
                request = RAGQueryRequest(message="What happened?", **scope)
                response = self.engine.query(request)
                stream = asyncio.run(collect_stream(self.engine, request))
                self.assertEqual(response.retrieval_method, "insufficient_evidence")
                self.assertEqual(stream[-1]["retrieval_method"], "insufficient_evidence")
                self.assertEqual(response.citations, [])
                self.assertEqual(stream[-1]["citations"], [])
        sync_create.assert_not_called()
        async_create.assert_not_awaited()

    def test_provider_backed_sync_and_sse_prompt_only_contain_in_scope_evidence(self):
        sync_create, async_create = self.enable_fake_providers()
        request = RAGQueryRequest(
            message="weather dial compass", book_id="atlas-a", book_title="Atlas",
            current_page=1, top_k=8,
        )
        response = self.engine.query(request)
        stream = asyncio.run(collect_stream(self.engine, request))

        for call in (sync_create.call_args, async_create.await_args):
            prompt = call.kwargs["messages"][0]["content"]
            self.assertIn("brass weather dial", prompt)
            self.assertNotIn("winter compass", prompt)
            self.assertNotIn("glass weather dial", prompt)
            self.assertNotIn("blue compass", prompt)

        self.assertEqual(
            [(citation.book_id, citation.page_number, citation.source) for citation in response.citations],
            [("atlas-a", 1, "indexed_passage")],
        )
        self.assertEqual(stream[-1]["citations"], [citation.model_dump() for citation in response.citations])

    def test_guarded_unindexed_reader_page_preserves_its_source(self):
        response = self.engine.query(RAGQueryRequest(
            message="Which instrument was visible?", book_id="reader-copy",
            current_page=2, current_page_text="At page two, the reader saw a brass dial.",
        ))
        self.assertEqual(
            [(citation.book_id, citation.page_number, citation.source) for citation in response.citations],
            [("reader-copy", 2, "reader_page")],
        )

    def test_provider_failure_returns_passages_without_provider_error_text(self):
        sync_create, async_create = self.enable_fake_providers()
        sync_create.side_effect = RuntimeError("private provider detail")
        async_create.side_effect = RuntimeError("private provider detail")
        request = RAGQueryRequest(
            message="weather dial", book_id="atlas-a", current_page=1,
        )

        sync = self.engine.query(request)
        events = asyncio.run(collect_stream(self.engine, request))
        self.assertEqual(sync.retrieval_method, "extractive_evidence_fallback")
        self.assertIn("brass weather dial", sync.response)
        self.assertNotIn("private provider detail", sync.response)
        self.assertEqual([event["type"] for event in events], ["token", "done"])
        self.assertEqual(events[0]["content"], sync.response)
        self.assertEqual(events[1]["citations"], [item.model_dump() for item in sync.citations])

    def test_guard_opt_out_restores_later_pages_for_the_same_book(self):
        response = self.engine.query(RAGQueryRequest(
            message="winter compass", book_id="atlas-a", current_page=1,
            enable_anti_spoiler=False,
        ))
        self.assertEqual({(citation.book_id, citation.page_number) for citation in response.citations},
                         {("atlas-a", 1), ("atlas-a", 2)})
        self.assertFalse(response.spoiler_guard_active)

    def test_ingestion_retry_reports_no_new_chunks(self):
        retry = self.engine.ingest_document(self.first_book)
        self.assertEqual(retry.chunks_indexed, 0)
        results = self.engine.search_chunks("weather", book_id="atlas-a", top_k=20)
        self.assertEqual(sorted(result.page_number for result in results), [1, 2])

    def test_invalid_ingestion_does_not_extend_the_index(self):
        with self.assertRaises(ValidationError):
            make_book("  ", "Atlas", "Invalid ID.")
        with self.assertRaises(ValidationError):
            IngestDocumentRequest(
                book_id="duplicate", book_title="Duplicate",
                pages=[PageTextItem(page_number=1, text=text) for text in ("First", "Second")],
            )
        new_book = make_book("weather-basics", "Weather Basics", "The wind sock tracked wind.")
        with patch.object(self.engine.embedder, "embed_documents", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                self.engine.ingest_document(new_book)
        self.assertEqual(self.engine.get_stats().total_chunks, 4)
        self.assertEqual(self.engine.ingest_document(new_book).chunks_indexed, 1)

    def test_pages_start_at_one(self):
        with self.assertRaises(ValidationError):
            RAGQueryRequest(message="test", current_page=0)
        with self.assertRaises(ValidationError):
            PageTextItem(page_number=0, text="Invalid page.")


if __name__ == "__main__":
    unittest.main()

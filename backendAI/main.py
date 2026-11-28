import asyncio
import os
import sys
import traceback
from contextlib import asynccontextmanager
from typing import Optional, List

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
import json
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from rag.models import (
    PageTextItem,
    IngestDocumentRequest,
    IngestResponse,
    RAGQueryRequest,
    RAGQueryResponse,
    CitationChunk,
    BookId,
    SearchChunkResult,
    RAGStatsResponse
)
from rag.engine import RAGEngine
from rag.evaluator import RAGEvaluator
from study_library import get_study_library
from study_mcp import mcp, streamable_http_app
from study_routes import router as study_router
from spoiler_scope import escalation_text, future_scope_escalation

# Load environment variables
load_dotenv()

API_KEY = os.getenv("GROQ_API_KEY")
groq_client = None

if API_KEY:
    try:
        from groq import Groq
        groq_client = Groq(api_key=API_KEY)
        print("✅ Groq client initialized successfully.")
    except Exception as e:
        print(f"⚠️ Warning: Could not initialize Groq client: {e}")
else:
    print("⚠️ GROQ_API_KEY not set. RAG will operate with local grounded retrieval.")

# Initialize RAG Engine & Evaluator
rag_engine = RAGEngine(groq_api_key=API_KEY)
rag_evaluator = RAGEvaluator(rag_engine)
mcp_app = streamable_http_app()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await asyncio.to_thread(get_study_library)
    try:
        async with mcp.session_manager.run():
            yield
    finally:
        await rag_engine.aclose()


app = FastAPI(
    title="NextChapter AI & RAG Backend",
    description="Reader AI and a page-scoped public study library",
    version="2.1.0",
    lifespan=lifespan,
)
app.include_router(study_router)

# CORS settings
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CommentRequest(BaseModel):
    text: str


class ModerationResult(BaseModel):
    is_appropriate: bool
    message: str
    reasons: List[str] = []


class ChatRequest(BaseModel):
    message: str
    book_id: Optional[BookId] = None
    book_title: str = ""
    current_page: int = Field(default=1, ge=1)
    total_pages: int = 0
    current_page_text: str = Field(default="", max_length=8000)
    enable_anti_spoiler: bool = True


class ChatResponse(BaseModel):
    response: str
    citations: List[CitationChunk] = []
    spoiler_guard_active: bool = False
    retrieval_method: str = "hybrid_rag"
    usage: Optional[dict] = None
    timings_ms: dict = Field(default_factory=dict)


class ImageRequest(BaseModel):
    prompt: str
    book_title: str = ""
    current_page: int = 1
    size: str = "1024x1024"


class ImageResponse(BaseModel):
    image_url: str
    prompt: str


@app.get("/api/usage")
async def usage_report():
    return rag_engine.get_usage_report()


@app.get("/health")
def health():
    return {"status": "ok", "study_editions": len(get_study_library().catalog().books)}


# ==========================================
# 1. RAG (Retrieval-Augmented Generation) API
# ==========================================

@app.post("/api/rag/ingest", response_model=IngestResponse)
async def rag_ingest_book(request: IngestDocumentRequest):
    """
    Ingest a book's extracted pages, run sliding-window semantic chunking,
    generate embeddings, and index into the hybrid vector store.
    """
    try:
        return rag_engine.ingest_document(request)
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Ingestion error: {str(e)}")


@app.post("/api/rag/query", response_model=RAGQueryResponse)
async def rag_query_book(request: RAGQueryRequest):
    """
    Execute grounded RAG query against book content with anti-spoiler metadata filtering.
    """
    try:
        result = rag_engine.query(request)
        return result
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"RAG query error: {str(e)}")


@app.post("/api/rag/search", response_model=List[SearchChunkResult])
async def rag_search_raw(query: str, book_id: Optional[str] = None, max_page: Optional[int] = None, top_k: int = 5):
    """
    Retrieve top-K matching chunks using hybrid dense + sparse BM25 retrieval without LLM synthesis.
    """
    try:
        return rag_engine.search_chunks(query=query, book_id=book_id, max_page=max_page, top_k=top_k)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/rag/status", response_model=RAGStatsResponse)
async def rag_status():
    """Return index statistics and status."""
    return rag_engine.get_stats()


@app.post("/api/rag/query/stream")
async def rag_query_stream(request: RAGQueryRequest):
    """
    Stream grounded RAG response deltas from the configured model provider.
    The final event includes citations, usage, and generation timing metadata.
    """
    async def event_generator():
        try:
            async for event in rag_engine.stream_query(request):
                yield f"data: {json.dumps(event)}\n\n"
        except Exception as e:
            err_data = {"type": "error", "error": str(e)}
            yield f"data: {json.dumps(err_data)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


class RAGEvaluationRequest(BaseModel):
    query: str
    book_id: str
    current_page: int = Field(default=1, ge=1)


@app.post("/api/rag/evaluate")
async def evaluate_rag_faithfulness(request: RAGEvaluationRequest):
    """
    Evaluates RAG Triad Groundedness & Context Relevance.
    Audits whether model responses are strictly entailed by cited book passages.
    """
    try:
        metrics = rag_evaluator.evaluate_query(
            query=request.query,
            book_id=request.book_id,
            current_page=request.current_page
        )
        return metrics
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==========================================
# 2. In-Book Chat Assistant (RAG Powered)
# ==========================================

@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Unified chat endpoint. If the book is indexed in the RAG store, performs grounded
    retrieval with page citations. Guarded requests require in-scope evidence.
    """
    try:
        print(f"Received chat request: {request.message[:60]}... | Book: {request.book_title} | Page: {request.current_page}")

        escalation = future_scope_escalation(
            request.message, request.current_page, request.total_pages
        )
        if escalation:
            return ChatResponse(
                response=escalation_text(
                    request.book_title, request.current_page, escalation.requested_page
                ),
                spoiler_guard_active=True,
                retrieval_method="spoiler_scope_escalation",
            )

        rag_req = RAGQueryRequest(
            message=request.message,
            book_id=request.book_id,
            book_title=request.book_title,
            current_page=request.current_page,
            total_pages=request.total_pages,
            current_page_text=request.current_page_text,
            # The signed-in reader must not be able to disable the server-side
            # page filter by changing a browser request.
            enable_anti_spoiler=True,
            top_k=4
        )

        rag_res = rag_engine.query(rag_req)

        return ChatResponse(
            response=rag_res.response,
            citations=rag_res.citations,
            spoiler_guard_active=rag_res.spoiler_guard_active,
            retrieval_method=rag_res.retrieval_method,
            usage=rag_res.usage,
            timings_ms=rag_res.timings_ms
        )

    except Exception as e:
        print(f"Error in chat endpoint: {type(e).__name__}: {str(e)}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/chat/stream")
async def chat_stream(request: ChatRequest):
    """Stream page-scoped reader answers as server-sent events.

    The existing backend hybrid retrieval/reranking pipeline supplies evidence
    before streaming model generation. Retrieval has a hard
    ``page_number <= current_page`` filter, and explicit requests for future
    pages are refused before any model call.
    """
    rag_req = RAGQueryRequest(
        message=request.message,
        book_id=request.book_id,
        book_title=request.book_title,
        current_page=request.current_page,
        total_pages=request.total_pages,
        current_page_text=request.current_page_text,
        enable_anti_spoiler=True,
        top_k=4,
    )

    async def event_generator():
        escalation = future_scope_escalation(
            request.message, request.current_page, request.total_pages
        )
        if escalation:
            answer = escalation_text(
                request.book_title, request.current_page, escalation.requested_page
            )
            yield f"data: {json.dumps({'type': 'escalation', 'reason': escalation.reason, 'current_page': request.current_page, 'requested_page': escalation.requested_page})}\n\n"
            yield f"data: {json.dumps({'type': 'token', 'content': answer, 'index': 0})}\n\n"
            yield f"data: {json.dumps({'type': 'done', 'citations': [], 'spoiler_guard_active': True, 'retrieval_method': 'spoiler_scope_escalation', 'escalated': True})}\n\n"
            return

        completed = False
        try:
            # Retrieval and reranking happen inside stream_query before model
            # generation; this endpoint does not ask the model to call a tool.
            async for event in rag_engine.stream_query(rag_req):
                completed = completed or event.get("type") == "done"
                yield f"data: {json.dumps(event)}\n\n"
        except Exception:
            # Do not leak backend/provider exception text to the reader.
            yield f"data: {json.dumps({'type': 'error', 'error': 'The reading assistant could not complete this request.'})}\n\n"
        if not completed:
            yield f"data: {json.dumps({'type': 'done', 'citations': [], 'spoiler_guard_active': True, 'retrieval_method': 'stream_incomplete', 'stream_error': True})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# ==========================================
# 3. Content Moderation
# ==========================================

@app.post("/api/moderate", response_model=ModerationResult)
async def moderate_comment(comment: CommentRequest):
    try:
        if not groq_client:
            return ModerationResult(
                is_appropriate=True,
                message="Comment allowed (Moderation offline)",
                reasons=[]
            )

        system_prompt = """
You are a STRICT content moderation engine.

You must output EXACTLY one of the following:

APPROVED

or

REJECTED: <comma-separated reasons>

Reject ANY content with:
- insults (idiot, stupid, dumb, moron, loser, trash, etc.)
- harassment, threats, bullying
- hate speech or discrimination
- explicit or sexual content
- violence or physical harm
- self-harm or suicide talk
- illegal activity
- profanity, rude or abusive language
- harmful opinions that attack people
"""

        model_to_use = rag_engine._resolve_groq_model() if rag_engine else "allam-2-7b"
        response = groq_client.chat.completions.create(
            model=model_to_use,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": comment.text},
            ],
            temperature=0,
            max_tokens=60,
        )
        rag_engine.usage_tracker.record(getattr(response, "usage", None), model_to_use, source="moderation")

        raw_result = response.choices[0].message.content or ""
        result = rag_engine._clean_response_text(raw_result).strip()

        if result == "APPROVED":
            return ModerationResult(
                is_appropriate=True,
                message="Comment allowed",
                reasons=[]
            )

        if result.startswith("REJECTED:"):
            reasons = result.split(":", 1)[1].strip().split(",")
            reasons = [r.strip() for r in reasons if r.strip()]

            return ModerationResult(
                is_appropriate=False,
                message="Comment rejected",
                reasons=reasons
            )

        return ModerationResult(
            is_appropriate=False,
            message="Comment rejected (unexpected model output)",
            reasons=["unclassified"]
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==========================================
# 4. Visual Cover Art Generation
# ==========================================

@app.post("/api/generate-image", response_model=ImageResponse)
async def generate_image(request: ImageRequest):
    """
    Generate an artistic visualization based on a text prompt using Pollinations.ai.
    """
    try:
        enhanced_prompt = f"{request.prompt}. Book: {request.book_title}, Page: {request.current_page}. High quality, detailed, artistic visualization."

        width, height = 1024, 1024
        if 'x' in request.size:
            try:
                w, h = request.size.split('x')
                width, height = int(w), int(h)
            except Exception:
                pass

        import urllib.parse
        encoded_prompt = urllib.parse.quote(enhanced_prompt)
        image_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width={width}&height={height}&nologo=true&enhance=true"

        return ImageResponse(
            image_url=image_url,
            prompt=enhanced_prompt
        )

    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


# The SDK serves /mcp. Keep this mount after the FastAPI routes.
app.mount("/", mcp_app)


# Local development only
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8001, reload=True)

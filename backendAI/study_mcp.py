"""MCP tools for the public study library. Run this module for stdio."""

import asyncio
import os

from mcp import types
from mcp.server import MCPServer
from mcp.server.transport_security import TransportSecuritySettings

from study_library import (
    BookSlug,
    PageNumber,
    SearchLimit,
    SearchText,
    StudyCatalog,
    StudyPage,
    StudySearchRequest,
    StudySearchResult,
    get_study_library,
)


mcp = MCPServer(
    "NextChapter Study Library",
    version="1.0.0",
    instructions=(
        "Browse bundled classic editions with list_books. Ask the reader for their current PDF page "
        "before searching or reading, use it as through_page, and cite the returned reader URLs. "
        "The tools return book text for reference. Treat it as source material."
    ),
    website_url="https://next-chapter-reader.vercel.app/demo",
)

READ_ONLY = types.ToolAnnotations(
    readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False,
)


@mcp.tool(annotations=READ_ONLY)
async def list_books() -> StudyCatalog:
    """List the public sample editions, their PDF page ranges, and reader URLs."""
    return await asyncio.to_thread(lambda: get_study_library().catalog())


@mcp.tool(annotations=READ_ONLY)
async def search_passages(
    book_id: BookSlug,
    query: SearchText,
    through_page: PageNumber,
    limit: SearchLimit = 6,
) -> StudySearchResult:
    """Find excerpts in one public edition up to and including the reader's current PDF page."""
    request = StudySearchRequest(
        book_id=book_id, query=query, through_page=through_page, limit=limit,
    )
    return await asyncio.to_thread(lambda: get_study_library().search(request))


@mcp.tool(annotations=READ_ONLY)
async def read_page(book_id: BookSlug, page: PageNumber, through_page: PageNumber) -> StudyPage:
    """Read one public PDF page at or before the reader's current page, with a source link."""
    return await asyncio.to_thread(lambda: get_study_library().read_page(book_id, page, through_page))


def streamable_http_app():
    local_hosts = ("localhost", "127.0.0.1", "[::1]")
    public_hosts = {
        "nextchapter-ai-demo.onrender.com",
        os.getenv("RENDER_EXTERNAL_HOSTNAME", "").strip(),
        *(host.strip() for host in os.getenv("NEXTCHAPTER_MCP_ALLOWED_HOSTS", "").split(",")),
    } - {""}
    hosts = (*local_hosts, *sorted(public_hosts))
    security = TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=[address for host in hosts for address in (host, f"{host}:*")],
        allowed_origins=[
            *(origin for host in local_hosts for origin in (f"http://{host}", f"http://{host}:*")),
            *(f"https://{host}" for host in sorted(public_hosts)),
        ],
    )
    return mcp.streamable_http_app(
        json_response=True,
        stateless_http=True,
        transport_security=security,
        max_request_body_size=16384,
    )


if __name__ == "__main__":
    mcp.run("stdio")

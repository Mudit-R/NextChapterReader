# NextChapter Study Library and MCP

Open the [guest study shelf](https://next-chapter-reader.vercel.app/demo). Open **Alice's Adventures in Wonderland**, choose **Find passages**, and search **white rabbit**. A result opens the exact PDF page. The notebook can save the excerpt, a bookmark, and your own note, then export them as Markdown. The web reader stores those entries in your browser.

The web search and MCP server share the same read-only index. It contains **504 pages** from the bundled *Alice's Adventures in Wonderland*, *Frankenstein*, and *The Time Machine* editions. The data includes the PDF fingerprints used to check that the text and page links still refer to the same edition.

## Connect an MCP client

Use **Streamable HTTP** with `https://nextchapter-ai-demo.onrender.com/mcp`. The server uses the [official MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk). It serves a public collection and requires no key.

| Tool | Use |
| --- | --- |
| `list_books` | Get edition IDs, PDF lengths, and reader URLs. |
| `search_passages` | Search one edition through a specific PDF page. |
| `read_page` | Read the extracted text of one page within the supplied range. |

Try `search_passages` with:

```json
{"book_id":"alice","query":"white rabbit","through_page":4}
```

The result includes a source link ending in `/demo/read/alice?page=4`. The cutoff is an inclusive physical PDF page number supplied by the caller. The server does not read a user's account, notebook, or reading history. MCP tools return source text. The connecting client handles any AI generation.

### Run locally

From `backendAI`:

```sh
python -m pip install -r requirements.txt
python -m uvicorn main:app --host 127.0.0.1 --port 8001
```

Connect to `http://127.0.0.1:8001/mcp`. For a client that launches a local subprocess, configure the backend Python interpreter as the command and the absolute path to `study_mcp.py` as the sole argument.

- `NEXTCHAPTER_WEB_URL` selects the site used for links in responses. Set it to `http://localhost:5173` to open results in a local Vite preview.
- The hosted MCP server accepts its Render hostname. For a custom hostname, set `NEXTCHAPTER_MCP_ALLOWED_HOSTS` to a comma-separated list of the exact hostnames. Requests from unrelated browser origins are rejected.
- `VITE_STUDY_API_URL` overrides the frontend's API base when you run the service elsewhere. The default is loopback port 8001 in the dev server and the hosted AI service in production.

The REST endpoints are `GET /api/study/books`, `POST /api/study/search` with the same JSON inputs, and `GET /api/study/books/{book_id}/pages/{page}?through_page=4`.

## Corpus provenance

The PDFs are the bundled [Planet eBook](https://www.planetebook.com/) editions. The searchable text omits layout and running headers while retaining physical PDF page numbers. The *Time Machine* PDF credits Planet eBook under **CC BY-NC 3.0 US**.

To regenerate the checked-in text after a PDF changes, install `pymupdf==1.28.2` in a development environment and run `python build_study_corpus.py` from `backendAI`. `python build_study_corpus.py --check` verifies a regeneration. The API builds an in-memory index from the bundled text at startup.

The [offline retrieval evaluation](RETRIEVAL_EVALUATION.md) uses a separate authored fixture. Recall from that benchmark describes retrieval on those labels.

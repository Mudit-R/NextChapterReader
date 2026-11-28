# NextChapter - Digital Library and AI Reading Platform

[![Live Application](https://img.shields.io/badge/Live%20Demo-Vercel%20Production-00d2ff?style=for-the-badge&logo=vercel&logoColor=white)](https://next-chapter-reader.vercel.app)
[![CI Pipeline](https://img.shields.io/github/actions/workflow/status/Mudit-R/NextChapterReader/ci.yml?branch=main&label=CI%20Pipeline&style=for-the-badge)](https://github.com/Mudit-R/NextChapterReader/actions)
[![Frontend](https://img.shields.io/badge/Frontend-React%2018%20%7C%20Vite-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![Backend AI](https://img.shields.io/badge/Backend%20AI-FastAPI%20%7C%20RAG-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Database](https://img.shields.io/badge/Database-Supabase%20PostgreSQL-3ECF8E?style=for-the-badge&logo=supabase&logoColor=white)](https://supabase.com)
[![LLM Inference](https://img.shields.io/badge/LLM-Groq-F05A28?style=for-the-badge)](https://groq.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](https://opensource.org/licenses/MIT)

> **Live Application:** [https://next-chapter-reader.vercel.app](https://next-chapter-reader.vercel.app)

---

## Live Deployment Links

- Frontend Application: [https://next-chapter-reader.vercel.app](https://next-chapter-reader.vercel.app)
- [Open the guest study shelf](https://next-chapter-reader.vercel.app/demo)
- [FastAPI service health](https://nextchapter-ai-demo.onrender.com/health)
- [Connect an MCP client](backendAI/STUDY_MCP.md)
- Database and Cloud Storage: [https://supabase.com](https://supabase.com)
- GitHub Source Repository: [https://github.com/Mudit-R/NextChapterReader](https://github.com/Mudit-R/NextChapterReader)

---

## Visual Preview

### 1. Live Book Catalog & Exploration Grid
![NextChapter Live Book Catalog](./gallery/explore_catalog.png)

### 2. Book Detail, Ratings & Discussion
![NextChapter Book Detail View](./gallery/book_detail.png)

### 3. In-Browser PDF Reader with Canvas Rendering (150% Zoom)
![NextChapter PDF Reader 150% Zoom](./gallery/pdf_reader_150_zoom.png)

---

## Overview

NextChapter is a full-stack digital reading and library management platform designed for seamless book exploration, high-performance in-browser PDF rendering, and AI-powered reading assistance.

Users can browse public-domain classics, customize their library shelves, track reading progress with visual metrics, and interact with an in-book grounded RAG assistant featuring a page-based retrieval filter to reduce spoilers based on the reader's current page.

## Try the study workflow

1. [Open Alice's Adventures in Wonderland](https://next-chapter-reader.vercel.app/demo/read/alice?page=4).
2. Search for **white rabbit** through page 4. Open the matching page or save the excerpt to your notebook.
3. Add a note, bookmark the page, or download the notebook as Markdown. Your notebook and progress stay in this browser.

The guest reader and the MCP server share a page-linked retrieval service over **504 pages across three bundled editions**. Load the same evidence from a compatible client using `list_books`, `search_passages`, or `read_page`. [MCP setup and API reference](backendAI/STUDY_MCP.md)

---

## Key Features

### 1. In-Book Grounded RAG Assistant with Anti-Spoiler Guardrails
- Grounded Question Answering: Retrieves relevant passages directly from the current book text to support answers to character, plot, and thematic questions. Generated answers may still be inaccurate.
- Book and page scope: A supplied book ID resolves only to that indexed edition. A title-only query requires a unique title. With the page cutoff active, later indexed passages are excluded from both response modes.
- Evidence inspector: Readers can expand excerpts beneath each answer and see whether they came from indexed passages or the current reader page. The page button is available when the citation matches the open book and its page is within that edition.
- Reader chat: Ask by typing or using your browser's microphone support. Each streamed answer shows the page cutoff captured when you asked. Stop or retry an interrupted answer. When the model is unavailable before it starts answering, the service can still return the closest passages with page links.
- Citation provenance: Indexed passages carry the originating book ID and page. Browser-supplied current-page text has a separate source label. With the page cutoff active, a request with no evidence returns an insufficient-evidence response before calling the model. Generated answers can still include details from model knowledge.
- Dynamic Model Resolver: Automatically routes synthesis requests through Groq Cloud API with fallbacks across Llama 3.3 70B, Allam 2 7B, and Qwen 2.5.
- Deep Reasoning Cleaner: Strips internal thought blocks and provides structured, cited responses.

[Offline retrieval evaluation](backendAI/RETRIEVAL_EVALUATION.md) compares BM25, hashed vectors, hybrid search, and reranking on page-labeled queries.

### 2. High-Performance In-Browser PDF Reader
- Canvas-Based Page Rendering: High-resolution PDF rendering powered by PDF.js with continuous vertical scroll and responsive width scaling.
- Default 150 Percent Zoom: Reader opens at an optimized 150% magnification level for reading comfort across mobile, tablet, and widescreen displays.
- Dual-Stage LRU Memory Caching: Renders lightweight thumbnails offscreen while maintaining high-resolution canvases for visible pages and immediate neighbors.
- Auto-Saving Progress: Tracks exact page number and percentage completion, persisting state to Supabase and localStorage.
- Offline Storage Support: Direct caching of document bytes in browser Cache API for instant reloads.

### 3. Bookmarking and Annotation Engine
- Multi-Color Text Highlighting: Select any passage on screen to highlight in yellow, green, pink, or blue.
- Persistent Highlighting: Highlight boundaries and color identifiers are preserved per book ID and re-applied across reading sessions.
- Interactive Bookmarks: Jump to bookmarked pages from the navigation panel or delete outdated markers with a single click.

### 4. AI Content Moderation Microservice
- Automated Screening: Asynchronous inspection of user comments, replies, and community reviews.
- Multi-Category Detection: Flags hate speech, toxicity, harassment, and severe profanity using structured Pydantic schemas.
- Non-Blocking Fallback: Automatically falls back to local heuristics if the AI microservice is cold-starting, ensuring user actions never hang.

### 5. Reading Analytics and Personal Dashboard
- Visual Activity Charts: Daily, weekly, and monthly reading volume graphs rendered with Recharts.
- Reading Goals and Streaks: Tracks daily consecutive reading streaks, total books read, and progress toward annual reading targets.
- Library Shelves: Categorizes titles into Currently Reading, Want to Read, and Completed.
- Statistics Aggregator: Computes estimated time spent reading, average reading velocity, and completion rates.

### 6. User Personalization and Customization
- Onboarding Flow: Tailored book recommendations based on user-selected genres, authors, and languages.
- Dual Theme System: High-contrast Dark and Light modes with persistent preference storage.
- Profile Management: Editable user avatars, usernames, and reading bios.

### 7. Community Discussion and Moderation
- Nested Discussion Threads: Real-time discussion boards per book with top-level comments and threaded replies.
- Upvoting and Reactions: Community ranking system for insightful discussions.
- User Reporting: Report offensive or inappropriate commentary with specific violation categories.

### 8. Admin Portal and Bulk Data Ingestion
- Batch CSV Uploads: Ingest dozens of books simultaneously using standard CSV templates with automated image and PDF association.
- Catalog Management: Direct editing of book titles, authors, descriptions, genre tags, and publication years.
- Storage Management: Direct integration with Supabase public storage buckets (`Book-storage`).

---

## Cloud Architecture

```text
[ Client Browser: React 18 + Vite SPA on Vercel ]
                    │
                    ├── Auth / REST ───> [ Supabase Cloud ]
                    │                      ├── PostgreSQL Database
                    │                      ├── Auth Service (Email & Google OAuth)
                    │                      └── Storage Bucket (Book-storage)
                    │
                    └── AI Requests ───> [ Render Web Service ]
                                           ├── FastAPI Python Backend
                                           ├── Grounded RAG Engine
                                           └── Groq Cloud API (Llama 3 / Allam / Qwen)
```

---

## Database Schema Breakdown

The platform runs on PostgreSQL via Supabase with complete Row-Level Security (RLS) policies:

| Table Name | Purpose | Access Control (RLS) |
| :--- | :--- | :--- |
| `public.books` | Book metadata, cover URLs, and Supabase Storage PDF links | Public read, admin write |
| `public.user_profiles` | User biographical info, favorite genres, authors, and themes | Public read, owner update |
| `public.user_books` | User library status (reading, read, want_to_read) and progress | Owner read and write |
| `public.book_ratings` | 1-to-5 star book reviews and ratings | Public read, user write |
| `public.book_reads` | Read event log for trending analytics and activity graphs | Public read, user write |
| `public.book_comments` | Top-level book discussion comments and upvote counters | Public read, authenticated write |
| `public.book_comment_replies` | Threaded replies to book comments | Public read, authenticated write |
| `public.book_comment_reactions`| Upvotes on comments | Public read, authenticated write |
| `public.book_reply_reactions`  | Upvotes on comment replies | Public read, authenticated write |
| `public.book_comment_reports`  | Moderation reports filed against comments | Authenticated user write |
| `public.book_reply_reports`    | Moderation reports filed against replies | Authenticated user write |
| `public.user_subscriptions`    | Membership tiers and subscription status | Owner read |
| `public.public_stats`          | Platform-wide counters (readers, pages read) | Public read |

---

## Tech Stack Summary

- Frontend: React 18, Vite, Tailwind CSS, Framer Motion, Lucide React, Recharts, PDF.js, React Router DOM, Socket.io Client
- Backend AI: FastAPI, Python 3.11, Pydantic, Uvicorn, Requests, Httpx
- Cloud Database: Supabase PostgreSQL, Supabase Storage, Supabase Auth
- AI Inference: Groq Cloud API

---

## Local Development and Deployment

### 1. Repository Setup
```bash
git clone https://github.com/Mudit-R/NextChapterReader.git
cd NextChapterReader
```

### 2. Frontend Configuration
```bash
cd frontend
npm install
npm run dev
```

### 3. Backend AI Configuration
```bash
cd backendAI
python -m venv venv
# On Windows:
.\venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt
python -m uvicorn main:app --host 0.0.0.0 --port 8001 --reload
```

---

The development reader uses the local AI API on port 8001. Use
`VITE_AI_SUGGESTION_URL` for an alternate development chat backend and
`VITE_STUDY_API_URL` for an alternate study API. Store `GROQ_API_KEY` on the
backend. The study search and MCP tools run without it.

## License

This project is licensed under the MIT License.

## Route loading

Pages, PDF readers, and the admin console load as separate route bundles with an
accessible loading message. In the local Vite production build, the main entry
JavaScript chunk changed from 1,867.14 kB (526.58 kB gzip) to 410.65 kB (126.62 kB
gzip). Shared and route chunks are additional downloads; these are build sizes,
not a measured page-load time or a reduction in total application code. The local
production browser check covered landing, privacy, and the protected library's
sign-in redirect. Authenticated reader/admin flows still require account testing.

Unknown URLs now show a dedicated recovery page with home and library links.
Route and authentication loading use the same accessible loading screen, with
reduced-motion support. Rendering failures offer reload and home navigation.
Local production browser checks verified an unknown URL and return-home flow;
these checks do not cover authenticated book reading or production deployment.

The PDF.js worker is bundled with the frontend. Page links in the study
library refer to physical pages of the bundled PDF editions. The signed-in
assistant uses the server-side Groq integration.

The local reader now reads and writes the connected `user_books.progress` field
and its `finished` status. A signed-in browser test saved page 2 and restored it
after reload. Other library and dashboard flows still need reconciliation with
the same schema before the application can be considered production-ready.

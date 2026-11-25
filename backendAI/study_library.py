"""Read-only retrieval over the bundled, page-aligned sample editions."""

import json
import os
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from rag.chunker import SemanticChunker
from rag.embeddings import HashedFeatureEmbedder
from rag.models import PageTextItem
from rag.vector_store import HybridVectorStore


BookSlug = Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9-]{0,63}$")]
SearchText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=240)]
PageNumber = Annotated[int, Field(ge=1, le=10000)]
SearchLimit = Annotated[int, Field(ge=1, le=8)]

_CORPUS = Path(__file__).with_name("study_corpus.json")
_STOP_WORDS = frozenset(
    "a an and are as at be by can could did do does for from had has have how i in is it of on or "
    "s that the their them then there these they this to was were what when where which who why "
    "will with would you your".split()
)


class StudyBookNotFound(LookupError):
    pass


class StudyPageOutOfScope(ValueError):
    pass


class StudyBook(BaseModel):
    id: BookSlug
    title: str
    author: str
    page_count: PageNumber
    first_text_page: PageNumber
    publisher: str
    edition_license: str | None = None
    reader_url: str
    pdf_url: str


class StudyCatalog(BaseModel):
    books: list[StudyBook]


class StudySearchRequest(BaseModel):
    book_id: BookSlug
    query: SearchText
    through_page: PageNumber
    limit: SearchLimit = 6


class StudyPassage(BaseModel):
    page: PageNumber
    excerpt: str
    reader_url: str


class StudySearchResult(BaseModel):
    book: StudyBook
    through_page: PageNumber
    passages: list[StudyPassage]


class StudyPage(BaseModel):
    book: StudyBook
    page: PageNumber
    text: str
    reader_url: str


@dataclass(frozen=True)
class _IndexedEdition:
    book: StudyBook
    pages: dict[int, str]
    index: HybridVectorStore


def _excerpt(text: str, match: re.Match[str], width: int = 330) -> str:
    """Keep a match and its immediate context in the preview."""
    if len(text) <= width:
        return text
    start = max(0, match.start() - 65)
    if start and " " in text[start:match.start()]:
        start = text.index(" ", start) + 1
    end = min(start + width, len(text))
    if end < len(text):
        last_space = text.rfind(" ", match.end(), end)
        if last_space > match.end():
            end = last_space
    return ("…" if start else "") + text[start:end].strip() + ("…" if end < len(text) else "")


class StudyLibrary:
    def __init__(self, corpus_path: Path, web_url: str):
        corpus = json.loads(corpus_path.read_text(encoding="utf-8"))
        if corpus.get("version") != 1:
            raise ValueError("Unsupported study corpus version.")
        self._editions: dict[str, _IndexedEdition] = {}
        chunker = SemanticChunker()
        for entry in corpus["editions"]:
            if entry["id"] in self._editions:
                raise ValueError(f"Duplicate study edition: {entry['id']}")
            book = StudyBook(
                **entry,
                reader_url=f"{web_url}/demo/read/{entry['id']}",
                pdf_url=f"{web_url}/pdfs/{entry['pdf']}",
            )
            pages = {int(page): text for page, text in entry["pages"].items()}
            if not pages or min(pages) < book.first_text_page or max(pages) > book.page_count:
                raise ValueError(f"Page metadata does not match the edition: {book.id}")
            index = HybridVectorStore(embedder=HashedFeatureEmbedder())
            index.add_chunks(chunker.chunk_document(
                book_id=book.id,
                book_title=book.title,
                author=book.author,
                pages=[PageTextItem(page_number=page, text=text) for page, text in pages.items()],
            ))
            self._editions[book.id] = _IndexedEdition(book, pages, index)

    def _edition(self, book_id: str) -> _IndexedEdition:
        edition = self._editions.get(book_id)
        if edition is None:
            raise StudyBookNotFound("That edition is not part of the study library. Use list_books for available IDs.")
        return edition

    def catalog(self) -> StudyCatalog:
        return StudyCatalog(books=[edition.book for edition in self._editions.values()])

    def search(self, request: StudySearchRequest) -> StudySearchResult:
        edition = self._edition(request.book_id)
        through_page = min(request.through_page, edition.book.page_count)
        result = StudySearchResult(book=edition.book, through_page=through_page, passages=[])
        terms = dict.fromkeys(
            word for word in re.findall(r"\b\w{2,}\b", request.query.lower())
            if word not in _STOP_WORDS
        )
        if not terms:
            return result
        keywords = re.compile(r"\b(?:" + "|".join(map(re.escape, terms)) + r")\b", re.IGNORECASE)
        ranked = edition.index.search(
            query=" ".join(terms),
            book_id=edition.book.id,
            max_page=through_page,
            top_k=len(edition.index.chunks),
            allow_legacy_title_alias=False,
        )
        seen_pages: set[int] = set()
        for chunk, _, _, _ in ranked:
            if chunk.page_number in seen_pages:
                continue
            match = keywords.search(chunk.text)
            if match is None:
                continue
            seen_pages.add(chunk.page_number)
            result.passages.append(StudyPassage(
                page=chunk.page_number,
                excerpt=_excerpt(chunk.text, match),
                reader_url=f"{edition.book.reader_url}?page={chunk.page_number}",
            ))
            if len(result.passages) == request.limit:
                break
        return result

    def read_page(self, book_id: str, page: int, through_page: int) -> StudyPage:
        edition = self._edition(book_id)
        if page > min(through_page, edition.book.page_count):
            raise StudyPageOutOfScope("That page is outside the requested reading range.")
        if page not in edition.pages:
            raise StudyPageOutOfScope("No searchable text is available for that PDF page.")
        return StudyPage(
            book=edition.book,
            page=page,
            text=edition.pages[page],
            reader_url=f"{edition.book.reader_url}?page={page}",
        )


@lru_cache(maxsize=1)
def get_study_library() -> StudyLibrary:
    web_url = os.getenv("NEXTCHAPTER_WEB_URL", "https://next-chapter-reader.vercel.app").rstrip("/")
    return StudyLibrary(_CORPUS, web_url)

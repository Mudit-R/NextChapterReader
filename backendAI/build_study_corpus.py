"""Extract page-aligned text from the checked-in sample PDFs."""

import argparse
import hashlib
import json
import re
import unicodedata
from pathlib import Path

import pymupdf


ROOT = Path(__file__).resolve().parents[1]
CORPUS_PATH = Path(__file__).with_name("study_corpus.json")
EDITIONS = (
    {
        "id": "alice",
        "title": "Alice's Adventures in Wonderland",
        "author": "Lewis Carroll",
        "pdf": "alices-adventures-in-wonderland.pdf",
        "first_text_page": 2,
    },
    {
        "id": "frankenstein",
        "title": "Frankenstein",
        "author": "Mary Shelley",
        "pdf": "frankenstein.pdf",
        "first_text_page": 2,
    },
    {
        "id": "time-machine",
        "title": "The Time Machine",
        "author": "H. G. Wells",
        "pdf": "the-time-machine.pdf",
        "first_text_page": 3,
        "edition_license": "CC BY-NC 3.0 US (Planet eBook PDF edition)",
    },
)


def clean_page(raw: str, title: str) -> str:
    raw = unicodedata.normalize("NFKC", raw)
    # These editions use custom font glyphs for some running page numbers.
    raw = "".join(char for char in raw if unicodedata.category(char) != "Co")
    raw = raw.replace("\u00ad", "")
    ignored = {title.casefold(), "free ebooks at planet ebook.com"}
    lines = [
        line.strip()
        for line in raw.splitlines()
        if line.strip() and not line.strip().isdigit()
        and line.strip().replace("’", "'").casefold() not in ignored
    ]
    text = "\n".join(lines)
    # PDF layout can separate a drop cap from the rest of its first word.
    text = re.sub(r"(?m)^([‘“\"']?[A-Z])\n(?=[a-z]{2,})", r"\1", text)
    return " ".join(text.split())


def extract_edition(edition: dict) -> dict:
    path = ROOT / "frontend" / "public" / "pdfs" / edition["pdf"]
    with pymupdf.open(path) as document:
        pages = {}
        for page_number in range(edition["first_text_page"], len(document) + 1):
            page = document[page_number - 1]
            flags = pymupdf.TEXTFLAGS_TEXT | pymupdf.TEXT_DEHYPHENATE
            text = clean_page(page.get_text("text", flags=flags), edition["title"])
            if text:
                pages[page_number] = text
        return {
            **edition,
            "page_count": len(document),
            "publisher": "Planet eBook",
            "source_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "pages": pages,
        }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if the checked-in corpus is stale.")
    args = parser.parse_args()
    corpus = {"version": 1, "editions": [extract_edition(edition) for edition in EDITIONS]}
    encoded = (json.dumps(corpus, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if args.check:
        if CORPUS_PATH.read_bytes() != encoded:
            raise SystemExit("Study corpus is stale. Run python build_study_corpus.py.")
    else:
        CORPUS_PATH.write_bytes(encoded)
    print(", ".join(f"{book['id']}: {len(book['pages'])} indexed pages" for book in corpus["editions"]))


if __name__ == "__main__":
    main()

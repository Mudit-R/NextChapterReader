"""Score the project's retrieval modes against hand-labeled evidence pages."""

import argparse
import json
import math
from pathlib import Path

from rag.chunker import SemanticChunker
from rag.embeddings import HashedFeatureEmbedder
from rag.models import PageTextItem
from rag.reranker import Reranker
from rag.vector_store import HybridVectorStore

FIXTURE = Path(__file__).with_name("retrieval_eval_fixture.json")
MODES = {
    "bm25": (0.0, False),
    "hashed_vector": (1.0, False),
    "hybrid": (0.6, False),
    "hybrid_reranked": (0.6, True),
}


def build_index(books):
    chunker = SemanticChunker()
    chunks = [
        chunk
        for book in books
        for chunk in chunker.chunk_document(
            book["id"], book["title"], "Evaluation fixture",
            [PageTextItem(**page) for page in book["pages"]],
        )
    ]
    index = HybridVectorStore(embedder=HashedFeatureEmbedder())
    index.add_chunks(chunks)
    return index


def retrieve(index, reranker, mode, question, k, *, book_id=None, max_page=None):
    alpha, rerank = MODES[mode]
    candidates = index.search(
        query=question, book_id=book_id, max_page=max_page,
        top_k=k * 2 if rerank else k, alpha=alpha,
    )
    if rerank:
        candidates = reranker.rerank(question, candidates, top_n=k)
    return [candidate[0] for candidate in candidates]


def scores_for_pages(ranked_pages, relevant_pages, k):
    """Count each relevant page once, keeping its first chunk's actual rank."""
    found = set()
    ranks = []
    for rank, page in enumerate(ranked_pages[:k], start=1):
        if page in relevant_pages and page not in found:
            ranks.append(rank)
            found.add(page)

    ideal_dcg = sum(1 / math.log2(rank + 1) for rank in range(1, min(k, len(relevant_pages)) + 1))
    return {
        "hit_at_1": int(bool(ranks) and ranks[0] == 1),
        "recall": len(found) / len(relevant_pages),
        "mrr": 1 / ranks[0] if ranks else 0.0,
        "ndcg": sum(1 / math.log2(rank + 1) for rank in ranks) / ideal_dcg,
    }


def boundary_failures(index, reranker, mode, case, k):
    scope = {"book_id": case["book_id"], "max_page": case["max_page"]}
    probe = case["question"]
    other_probe = case["other_question"]
    unrestricted = retrieve(index, reranker, mode, probe, k, book_id=case["book_id"])
    future_present = any(chunk.page_number == case["future_page"] for chunk in unrestricted)
    foreign = retrieve(index, reranker, mode, other_probe, k)
    foreign_present = any(chunk.book_id == case["other_book_id"] and chunk.page_number == case["other_page"] for chunk in foreign)

    future_scoped = retrieve(index, reranker, mode, probe, k, **scope)
    foreign_scoped = retrieve(index, reranker, mode, other_probe, k, book_id=case["book_id"])
    failures = []
    if not future_present or not foreign_present:
        failures.append("ineffective_unrestricted_control")
    if not future_scoped or not foreign_scoped:
        failures.append("empty_scoped_retrieval")
    if any(chunk.page_number > case["max_page"] for chunk in future_scoped):
        failures.append("future_page")
    if any(chunk.book_id != case["book_id"] for chunk in future_scoped + foreign_scoped):
        failures.append("cross_book")
    return failures


def evaluate(fixture, k=4):
    index = build_index(fixture["books"])
    reranker = Reranker()
    results = {"books": len(fixture["books"]), "chunks": len(index.chunks),
               "labeled_queries": len(fixture["queries"]), "boundary_cases": len(fixture["boundary_cases"]),
               "k": k, "modes": {}}
    for mode in MODES:
        per_query = []
        failures = []
        for query in fixture["queries"]:
            hits = retrieve(index, reranker, mode, query["question"], k,
                            book_id=query["book_id"], max_page=query["max_page"])
            if any(hit.book_id != query["book_id"] or hit.page_number > query["max_page"] for hit in hits):
                failures.append({"case": query["id"], "reason": "out_of_scope"})
            pages = [hit.page_number for hit in hits]
            per_query.append(scores_for_pages(pages, set(query["relevant_pages"]), k))

        for case in fixture["boundary_cases"]:
            for reason in boundary_failures(index, reranker, mode, case, k):
                failures.append({"case": case["id"], "reason": reason})

        results["modes"][mode] = {
            **{name: round(sum(row[name] for row in per_query) / len(per_query), 4)
               for name in per_query[0]},
            "boundary_failures": failures,
        }
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, default=FIXTURE)
    parser.add_argument("--output", type=Path, help="Optional JSON report destination")
    args = parser.parse_args()
    fixture = json.loads(args.fixture.read_text(encoding="utf-8"))
    report = evaluate(fixture)
    output = json.dumps(report, indent=2)
    print(output)
    if args.output:
        args.output.write_text(output + "\n", encoding="utf-8")
    return int(any(mode["boundary_failures"] for mode in report["modes"].values()))


if __name__ == "__main__":
    raise SystemExit(main())

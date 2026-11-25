# Offline NextChapter retrieval evaluation

Run these commands from `backendAI` with the backend requirements installed:

```sh
python evaluate_retrieval.py --output retrieval_report.json
python -m unittest test_retrieval_evaluation test_retrieval_scope -v
```

The corpus comprises 30 authored pages across three fictional books and 60 questions with manually assigned evidence pages. Each page has a question with the whole book visible and a second question capped at that page. Passages about similar objects and events recur across books. Six additional scope cases check the current-page cutoff and book isolation independently. An unrestricted retrieval must surface the designated forbidden evidence for the scope case to pass.

The command uses the application chunker, index, and reranker with the local hashed embedding fallback. It needs no model downloads, credentials, or network calls. Repeated chunks from the same page count as one relevant page. Their ranks are retained, so duplicates still take up retrieval slots. The report contains macro-averaged page-level metrics and exits with a nonzero status when a scope check fails. CI runs the regression suite.

| Retrieval mode | Hit@1 | Recall@4 | MRR@4 | nDCG@4 |
| --- | ---: | ---: | ---: | ---: |
| BM25 | 91.67% | 96.67% | 0.9389 | 0.9460 |
| Hashed vectors | 78.33% | 96.67% | 0.8528 | 0.8814 |
| Hybrid | 93.33% | 98.33% | 0.9542 | 0.9615 |
| Hybrid with reranking | 91.67% | 98.33% | 0.9458 | 0.9554 |

All six scope cases passed in each mode. Hybrid retrieval recovered one additional evidence page over BM25 in the top four. The lexical reranker preserved that recall and slightly lowered first-rank performance on these fixtures. These results apply to the authored corpus and hashed embeddings. Production traffic, generated answer quality, and whether a model independently discloses later plot details require separate evaluation.

"""Regression tests for the offline retrieval report and evidence boundaries."""

import json
import unittest

from evaluate_retrieval import FIXTURE, evaluate, scores_for_pages


class RetrievalEvaluationTests(unittest.TestCase):
    def test_duplicate_chunks_do_not_inflate_page_recall(self):
        scores = scores_for_pages([3, 3, 8, 9], {3, 8}, 4)
        self.assertEqual(scores["recall"], 1.0)
        self.assertEqual(scores["mrr"], 1.0)
        self.assertLess(scores["ndcg"], 1.0)

    def test_irrelevant_candidates_have_zero_ranking_scores(self):
        scores = scores_for_pages([2, 3, 4], {1}, 4)
        self.assertTrue(all(score == 0.0 for score in scores.values()))

    def test_fixture_labels_reference_visible_pages(self):
        fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        pages = {book["id"]: {page["page_number"] for page in book["pages"]} for book in fixture["books"]}
        for query in fixture["queries"]:
            with self.subTest(query=query["id"]):
                self.assertTrue(query["relevant_pages"])
                self.assertTrue(set(query["relevant_pages"]) <= pages[query["book_id"]])
                self.assertLessEqual(max(query["relevant_pages"]), query["max_page"])

    def test_offline_retrieval_respects_target_book_and_cutoff(self):
        report = evaluate(json.loads(FIXTURE.read_text(encoding="utf-8")))
        self.assertEqual(report["labeled_queries"], 60)
        self.assertEqual(report["boundary_cases"], 6)
        for name, mode in report["modes"].items():
            with self.subTest(mode=name):
                self.assertEqual(mode["boundary_failures"], [])
                self.assertGreater(mode["recall"], 0.75)


if __name__ == "__main__":
    unittest.main()

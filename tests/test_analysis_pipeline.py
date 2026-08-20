import csv
import tempfile
import unittest
from pathlib import Path

from reddit_research.analysis import EvidenceItem, analyze_synthetic_fixture
from reddit_research.collection_plan import SUBREDDITS
from reddit_research.reporting import anonymized_excerpt, generate_reports


FIXTURE_PATH = Path(__file__).parent / "fixtures" / "synthetic_corpus.json"


class AnalysisPipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = analyze_synthetic_fixture(FIXTURE_PATH)

    def test_builds_post_and_comment_evidence(self):
        self.assertTrue(self.result.synthetic)
        self.assertEqual(len(self.result.evidence), 24)
        self.assertEqual(
            {item.subreddit for item in self.result.evidence if item.source_type == "post"},
            set(SUBREDDITS),
        )
        self.assertGreater(len(self.result.matches), 20)

    def test_problem_solution_roles_and_contexts_are_present(self):
        roles = {
            role for match in self.result.matches for role in match.problem_solution_roles
        }
        contexts = {context for match in self.result.matches for context in match.work_contexts}
        self.assertTrue(
            {
                "problem",
                "frustration",
                "attempted_solution",
                "recommended_solution",
                "solution_reported_successful",
                "solution_reported_unsuccessful",
            }.issubset(roles)
        )
        self.assertTrue(
            {
                "agency",
                "in_house_practitioner",
                "small_business_owner",
                "entrepreneur_or_founder",
                "unknown",
            }.issubset(contexts)
        )

    def test_excerpt_redacts_identity_like_strings(self):
        item = EvidenceItem(
            evidence_id="synthetic_redaction",
            post_id="synthetic_redaction",
            subreddit="marketing",
            source_type="comment",
            text="Ask u/example or @example and email name@example.com at https://example.com.",
            created_utc="2026-01-01T00:00:00+00:00",
            score=0,
            permalink="synthetic://redaction",
            views=("new",),
        )
        excerpt = anonymized_excerpt(item)
        self.assertNotIn("example", excerpt)
        self.assertIn("[person]", excerpt)
        self.assertIn("[email]", excerpt)
        self.assertIn("[link]", excerpt)

    def test_generates_all_requested_synthetic_artifacts(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            artifacts = generate_reports(self.result, Path(temporary_directory))
            self.assertEqual(len(artifacts.dossier_paths), 8)
            self.assertTrue(all(path.exists() for path in artifacts.dossier_paths))
            synthesis = artifacts.synthesis_path.read_text(encoding="utf-8")
            for section in (
                "## 3. Ranked list of common digital-marketing problems",
                "## 4. Differences among practitioners, agencies, and owners",
                "## 5. Emerging curriculum issues",
                "## 6. Representative anonymized language",
                "## 7. What students need to understand that textbooks may be behind on",
                "## 8. What changed in digital marketing in 2026",
                "## 9. Quantitative support",
                "## 10. Contrarian viewpoints",
            ):
                self.assertIn(section, synthesis)
            self.assertIn("Synthetic development output", synthesis)
            with artifacts.ranked_problems_path.open(encoding="utf-8-sig", newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertGreater(len(rows), 0)
            self.assertEqual([int(row["rank"]) for row in rows], list(range(1, len(rows) + 1)))
            self.assertNotIn("ai_opportunity", {row["pattern_name"] for row in rows})


if __name__ == "__main__":
    unittest.main()

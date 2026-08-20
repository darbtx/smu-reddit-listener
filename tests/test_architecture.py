import json
import sqlite3
import unittest
from pathlib import Path

from reddit_research.collection_plan import (
    COLLECTION_VIEWS,
    COMMENT_PLAN,
    LIVE_TEST_PROFILE,
    PRODUCTION_PROFILE,
    SUBREDDITS,
)
from reddit_research.database import SCHEMA_PATH
from reddit_research.taxonomy import (
    EVIDENCE_TYPES,
    PROBLEM_SOLUTION_ROLES,
    STANCE_PATTERNS,
    TAXONOMY,
    WORK_CONTEXTS,
    all_patterns,
)


class ArchitectureTests(unittest.TestCase):
    def test_collection_matrix_has_two_views_per_subreddit(self):
        self.assertEqual(len(COLLECTION_VIEWS), 16)
        for subreddit in SUBREDDITS:
            views = [view for view in COLLECTION_VIEWS if view.subreddit == subreddit]
            self.assertEqual({(view.sort, view.time_filter) for view in views}, {("top", "year"), ("new", None)})
            self.assertTrue(all(view.post_limit == 200 for view in views))

    def test_comment_plan_never_exceeds_twenty(self):
        self.assertEqual(COMMENT_PLAN.top_limit + COMMENT_PLAN.controversial_limit, COMMENT_PLAN.total_limit)
        self.assertEqual(COMMENT_PLAN.total_limit, 20)

    def test_live_and_production_profiles(self):
        self.assertEqual(PRODUCTION_PROFILE.post_limit_per_view, 200)
        self.assertEqual(PRODUCTION_PROFILE.comment_plan.total_limit, 20)
        self.assertEqual(LIVE_TEST_PROFILE.post_limit_per_view, 5)
        self.assertEqual(LIVE_TEST_PROFILE.comment_plan.total_limit, 5)

    def test_taxonomy_names_are_unique(self):
        names = [item.name for item in all_patterns()]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(
            {section.name for section in TAXONOMY},
            {
                "market_and_customer",
                "measurement_and_attribution",
                "paid_media",
                "seo_and_search",
                "social_and_community",
                "content_and_brand",
                "owned_channels_and_conversion",
                "ai_and_automation",
                "strategy_and_market_change",
                "resources_tools_and_operations",
            },
        )
        self.assertIn("contrarian", {item.name for item in STANCE_PATTERNS})
        self.assertIn("objection_or_dissent", EVIDENCE_TYPES)
        self.assertTrue(
            {
                "problem",
                "frustration",
                "attempted_solution",
                "recommended_solution",
                "solution_reported_successful",
                "solution_reported_unsuccessful",
            }.issubset(PROBLEM_SOLUTION_ROLES)
        )
        self.assertIn("small_business_owner", WORK_CONTEXTS)

    def test_schema_preserves_collection_provenance(self):
        connection = sqlite3.connect(":memory:")
        connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        columns = {
            row[1]
            for row in connection.execute("PRAGMA table_info(collection_view_runs)")
        }
        self.assertTrue(
            {
                "sort_method",
                "time_filter",
                "limit_requested",
                "comment_limit_requested",
                "posts_returned",
                "listing_cap_hit",
                "fetched_at_utc",
            }.issubset(columns)
        )
        connection.close()

    def test_fixture_is_synthetic_and_contains_no_identity_fields(self):
        fixture_path = Path(__file__).parent / "fixtures" / "synthetic_corpus.json"
        payload = json.loads(fixture_path.read_text(encoding="utf-8"))
        self.assertTrue(payload["synthetic"])
        self.assertEqual({post["subreddit"] for post in payload["posts"]}, set(SUBREDDITS))
        serialized = json.dumps(payload).lower()
        for forbidden in ("username", "author", "profile"):
            self.assertNotIn(f'"{forbidden}"', serialized)


if __name__ == "__main__":
    unittest.main()

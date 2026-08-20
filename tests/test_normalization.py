import sqlite3
import tempfile
import unittest
from pathlib import Path

from reddit_research.database import initialize_database
from reddit_research.normalization import NORMALIZED_SCHEMA_VERSION, load_sqlite_corpus


class NormalizationTests(unittest.TestCase):
    def test_sqlite_and_fixture_contract_fields_are_canonical(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            db_path = Path(temporary_directory) / "test.sqlite3"
            initialize_database(db_path)
            connection = sqlite3.connect(db_path)
            connection.execute(
                """INSERT INTO collection_runs
                   (id, started_at_utc, finished_at_utc, status, plan_name)
                   VALUES (1, '2026-01-01T00:00:00+00:00', '2026-01-01T00:01:00+00:00',
                           'completed', 'test')"""
            )
            connection.execute(
                """INSERT INTO collection_view_runs
                   (id, collection_run_id, subreddit, sort_method, time_filter,
                    limit_requested, comment_limit_requested, posts_returned,
                    listing_cap_hit, fetched_at_utc, finished_at_utc, status)
                   VALUES (1, 1, 'marketing', 'top', 'year', 5, 5, 1, 0,
                           '2026-01-01T00:00:00+00:00',
                           '2026-01-01T00:01:00+00:00', 'completed')"""
            )
            connection.execute(
                """INSERT INTO posts
                   (reddit_id, subreddit, title, body, created_utc, score,
                    comment_count, permalink, collected_at_utc)
                   VALUES ('abc123', 'marketing', 'Title', 'Body',
                           '2026-01-01T00:00:00+00:00', 10, 1,
                           'https://www.reddit.com/r/marketing/comments/abc123/',
                           '2026-01-01T00:01:00+00:00')"""
            )
            connection.execute(
                """INSERT INTO comments
                   (reddit_id, post_reddit_id, subreddit, body, created_utc,
                    score, permalink, collected_at_utc)
                   VALUES ('def456', 'abc123', 'marketing', 'Comment body',
                           '2026-01-01T00:00:30+00:00', 4,
                           'https://www.reddit.com/r/marketing/comments/abc123/x/def456/',
                           '2026-01-01T00:01:00+00:00')"""
            )
            connection.execute(
                """INSERT INTO post_observations
                   (collection_view_run_id, post_reddit_id, listing_position,
                    observed_score, observed_comment_count)
                   VALUES (1, 'abc123', 1, 10, 1)"""
            )
            connection.commit()
            connection.close()

            payload = load_sqlite_corpus(db_path)
            self.assertEqual(payload["normalized_schema_version"], NORMALIZED_SCHEMA_VERSION)
            self.assertFalse(payload["synthetic"])
            post = payload["posts"][0]
            self.assertEqual(
                set(post),
                {
                    "reddit_id",
                    "subreddit",
                    "title",
                    "body",
                    "created_utc",
                    "score",
                    "comment_count",
                    "permalink",
                    "views",
                    "comments",
                },
            )
            self.assertEqual(post["views"], ["top:year"])
            self.assertEqual(post["comments"][0]["reddit_id"], "def456")
            self.assertNotIn("author", str(payload).lower())


if __name__ == "__main__":
    unittest.main()


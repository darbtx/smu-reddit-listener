"""SQLite persistence and clean CSV exports."""

from __future__ import annotations

import csv
import sqlite3
from pathlib import Path
from typing import Any, Iterable


SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database(db_path: Path) -> None:
    with connect(db_path) as connection:
        connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))


def upsert_post(connection: sqlite3.Connection, post: dict[str, Any]) -> None:
    connection.execute(
        """
        INSERT INTO posts (
            reddit_id, subreddit, title, body, created_utc, score,
            comment_count, permalink, collected_at_utc
        ) VALUES (
            :reddit_id, :subreddit, :title, :body, :created_utc, :score,
            :comment_count, :permalink, :collected_at_utc
        )
        ON CONFLICT(reddit_id) DO UPDATE SET
            subreddit = excluded.subreddit,
            title = excluded.title,
            body = excluded.body,
            score = excluded.score,
            comment_count = excluded.comment_count,
            permalink = excluded.permalink,
            collected_at_utc = excluded.collected_at_utc
        """,
        post,
    )


def upsert_comments(
    connection: sqlite3.Connection, comments: Iterable[dict[str, Any]]
) -> None:
    connection.executemany(
        """
        INSERT INTO comments (
            reddit_id, post_reddit_id, subreddit, body, created_utc,
            score, permalink, collected_at_utc
        ) VALUES (
            :reddit_id, :post_reddit_id, :subreddit, :body, :created_utc,
            :score, :permalink, :collected_at_utc
        )
        ON CONFLICT(reddit_id) DO UPDATE SET
            post_reddit_id = excluded.post_reddit_id,
            subreddit = excluded.subreddit,
            body = excluded.body,
            score = excluded.score,
            permalink = excluded.permalink,
            collected_at_utc = excluded.collected_at_utc
        """,
        comments,
    )


def record_post_observation(
    connection: sqlite3.Connection,
    view_run_id: int,
    post: dict[str, Any],
    listing_position: int,
) -> None:
    connection.execute(
        """
        INSERT INTO post_observations (
            collection_view_run_id, post_reddit_id, listing_position,
            observed_score, observed_comment_count
        ) VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(collection_view_run_id, post_reddit_id) DO UPDATE SET
            listing_position = excluded.listing_position,
            observed_score = excluded.observed_score,
            observed_comment_count = excluded.observed_comment_count
        """,
        (
            view_run_id,
            post["reddit_id"],
            listing_position,
            post["score"],
            post["comment_count"],
        ),
    )


def record_comment_observation(
    connection: sqlite3.Connection,
    view_run_id: int,
    comment: dict[str, Any],
    selection_method: str,
    selection_rank: int,
    contrarian_candidate: bool,
) -> None:
    connection.execute(
        """
        INSERT INTO comment_observations (
            collection_view_run_id, comment_reddit_id, post_reddit_id,
            selection_method, selection_rank, contrarian_candidate, observed_score
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(collection_view_run_id, comment_reddit_id) DO UPDATE SET
            selection_method = excluded.selection_method,
            selection_rank = excluded.selection_rank,
            contrarian_candidate = excluded.contrarian_candidate,
            observed_score = excluded.observed_score
        """,
        (
            view_run_id,
            comment["reddit_id"],
            comment["post_reddit_id"],
            selection_method,
            selection_rank,
            int(contrarian_candidate),
            comment["score"],
        ),
    )


def _export_query(connection: sqlite3.Connection, query: str, output_path: Path) -> None:
    cursor = connection.execute(query)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow([column[0] for column in cursor.description])
        writer.writerows(cursor)


def export_csv(db_path: Path, export_dir: Path) -> tuple[Path, Path]:
    posts_path = export_dir / "posts.csv"
    comments_path = export_dir / "comments.csv"
    with connect(db_path) as connection:
        _export_query(
            connection,
            """SELECT reddit_id, subreddit, title, body, created_utc, score,
                      comment_count, permalink, collected_at_utc
               FROM posts ORDER BY created_utc DESC""",
            posts_path,
        )
        _export_query(
            connection,
            """SELECT reddit_id, post_reddit_id, subreddit, body, created_utc,
                      score, permalink, collected_at_utc
               FROM comments ORDER BY created_utc DESC""",
            comments_path,
        )
    return posts_path, comments_path

"""Canonical, identity-minimized corpus contract for every analysis input."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any

from .database import connect


NORMALIZED_SCHEMA_VERSION = 1


def view_key(sort_method: str, time_filter: str | None) -> str:
    return f"{sort_method}:{time_filter}" if time_filter else sort_method


def normalize_corpus(payload: dict[str, Any]) -> dict[str, Any]:
    """Return only the fields the downstream analysis contract accepts."""
    normalized_posts: list[dict[str, Any]] = []
    seen_posts: set[str] = set()
    seen_comments: set[str] = set()
    for source_post in payload.get("posts", []):
        post_id = str(source_post["reddit_id"])
        if post_id in seen_posts:
            raise ValueError(f"Duplicate post ID in normalized corpus: {post_id}")
        seen_posts.add(post_id)
        raw_views = source_post.get("views")
        if raw_views is None:
            raw_view = source_post.get("view", "unknown")
            raw_views = [raw_view]
        views = sorted({str(value) for value in raw_views if value}) or ["unknown"]
        post_created = str(source_post["created_utc"])
        post_permalink = str(source_post.get("permalink", ""))
        comments: list[dict[str, Any]] = []
        for source_comment in source_post.get("comments", []):
            comment_id = str(source_comment["reddit_id"])
            if comment_id in seen_comments:
                raise ValueError(f"Duplicate comment ID in normalized corpus: {comment_id}")
            seen_comments.add(comment_id)
            comments.append(
                {
                    "reddit_id": comment_id,
                    "body": str(source_comment.get("body", "")),
                    "created_utc": str(source_comment.get("created_utc", post_created)),
                    "score": int(source_comment.get("score", 0)),
                    "permalink": str(source_comment.get("permalink", post_permalink)),
                }
            )
        normalized_posts.append(
            {
                "reddit_id": post_id,
                "subreddit": str(source_post["subreddit"]),
                "title": str(source_post.get("title", "")),
                "body": str(source_post.get("body", "")),
                "created_utc": post_created,
                "score": int(source_post.get("score", 0)),
                "comment_count": int(source_post.get("comment_count", len(comments))),
                "permalink": post_permalink,
                "views": views,
                "comments": comments,
            }
        )
    return {
        "normalized_schema_version": NORMALIZED_SCHEMA_VERSION,
        "source_version": int(
            payload.get("source_version", payload.get("fixture_version", 0))
        ),
        "synthetic": bool(payload.get("synthetic", False)),
        "notice": str(payload.get("notice", "")),
        "posts": normalized_posts,
    }


def load_sqlite_corpus(db_path: Path) -> dict[str, Any]:
    """Map canonical SQLite rows into the same contract as synthetic fixtures."""
    with connect(db_path) as connection:
        view_rows = connection.execute(
            """SELECT po.post_reddit_id, cvr.sort_method, cvr.time_filter
               FROM post_observations AS po
               JOIN collection_view_runs AS cvr ON cvr.id = po.collection_view_run_id
               WHERE cvr.status = 'completed'"""
        ).fetchall()
        views_by_post: dict[str, set[str]] = defaultdict(set)
        for row in view_rows:
            views_by_post[row["post_reddit_id"]].add(
                view_key(row["sort_method"], row["time_filter"])
            )

        comments_by_post: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in connection.execute(
            """SELECT reddit_id, post_reddit_id, body, created_utc, score, permalink
               FROM comments ORDER BY created_utc, reddit_id"""
        ):
            comments_by_post[row["post_reddit_id"]].append(
                {
                    "reddit_id": row["reddit_id"],
                    "body": row["body"],
                    "created_utc": row["created_utc"],
                    "score": row["score"],
                    "permalink": row["permalink"],
                }
            )

        posts = []
        for row in connection.execute(
            """SELECT reddit_id, subreddit, title, body, created_utc, score,
                      comment_count, permalink
               FROM posts ORDER BY created_utc, reddit_id"""
        ):
            post_id = row["reddit_id"]
            posts.append(
                {
                    "reddit_id": post_id,
                    "subreddit": row["subreddit"],
                    "title": row["title"],
                    "body": row["body"],
                    "created_utc": row["created_utc"],
                    "score": row["score"],
                    "comment_count": row["comment_count"],
                    "permalink": row["permalink"],
                    "views": sorted(views_by_post.get(post_id, {"unknown"})),
                    "comments": comments_by_post.get(post_id, []),
                }
            )
    return normalize_corpus(
        {
            "source_version": 1,
            "synthetic": False,
            "notice": "Normalized from the authenticated Reddit collection database.",
            "posts": posts,
        }
    )


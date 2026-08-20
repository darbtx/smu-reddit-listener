"""Authenticated Reddit collector. No API request occurs merely by importing this module."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Callable

import praw
from praw.exceptions import APIException
from prawcore.exceptions import RequestException, ResponseException, ServerError
from tenacity import before_sleep_log, retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from .config import Settings
from .collection_plan import (
    COLLECTION_VIEWS,
    PRODUCTION_PROFILE,
    CollectionProfile,
    CollectionView,
    CommentPlan,
)
from .database import (
    connect,
    initialize_database,
    record_comment_observation,
    record_post_observation,
    upsert_comments,
    upsert_post,
)
from .preflight import PreflightResult


REDDIT_BASE_URL = "https://www.reddit.com"

LOGGER = logging.getLogger("reddit_research")
RETRYABLE_ERRORS = (APIException, RequestException, ResponseException, ServerError)


def utc_iso(timestamp: float | None = None) -> str:
    moment = datetime.now(timezone.utc) if timestamp is None else datetime.fromtimestamp(timestamp, timezone.utc)
    return moment.isoformat()


def configure_logging(log_path: Any) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[logging.FileHandler(log_path, encoding="utf-8"), logging.StreamHandler()],
    )


def build_reddit(settings: Settings) -> praw.Reddit:
    """Create a read-only authenticated client; credentials are never logged."""
    reddit = praw.Reddit(
        client_id=settings.client_id,
        client_secret=settings.client_secret,
        user_agent=settings.user_agent,
        ratelimit_seconds=300,
        requestor_kwargs={"timeout": 30},
    )
    reddit.read_only = True
    return reddit


@retry(
    retry=retry_if_exception_type(RETRYABLE_ERRORS),
    wait=wait_exponential(multiplier=2, min=2, max=60),
    stop=stop_after_attempt(5),
    before_sleep=before_sleep_log(LOGGER, logging.WARNING),
    reraise=True,
)
def _with_retries(operation: Callable[[], Any]) -> Any:
    return operation()


def _post_record(submission: Any, collected_at: str) -> dict[str, Any]:
    return {
        "reddit_id": submission.id,
        "subreddit": str(submission.subreddit),
        "title": submission.title or "",
        "body": submission.selftext or "",
        "created_utc": utc_iso(submission.created_utc),
        "score": int(submission.score),
        "comment_count": int(submission.num_comments),
        "permalink": REDDIT_BASE_URL + submission.permalink,
        "collected_at_utc": collected_at,
    }


def _substantive_comments(
    submission: Any,
    collected_at: str,
    sort_method: str,
    limit: int,
    minimum_characters: int,
) -> list[dict[str, Any]]:
    submission.comment_sort = sort_method
    submission.comment_limit = limit
    _with_retries(lambda: submission.comments.replace_more(limit=0))
    records: list[dict[str, Any]] = []
    for comment in submission.comments.list():
        body = (getattr(comment, "body", "") or "").strip()
        if body in {"[deleted]", "[removed]"} or len(body) < minimum_characters:
            continue
        records.append(
            {
                "reddit_id": comment.id,
                "post_reddit_id": submission.id,
                "subreddit": str(submission.subreddit),
                "body": body,
                "created_utc": utc_iso(comment.created_utc),
                "score": int(comment.score),
                "permalink": REDDIT_BASE_URL + comment.permalink,
                "collected_at_utc": collected_at,
            }
        )
        if len(records) == limit:
            break
    return records


def _comment_sample(
    reddit: praw.Reddit,
    submission: Any,
    collected_at: str,
    plan: CommentPlan,
) -> list[tuple[dict[str, Any], str, int, bool]]:
    selected: dict[str, tuple[dict[str, Any], str, int, bool]] = {}

    top_comments = _substantive_comments(
        submission,
        collected_at,
        sort_method="top",
        limit=plan.top_limit,
        minimum_characters=plan.minimum_characters,
    )
    for rank, comment in enumerate(top_comments, start=1):
        selected[comment["reddit_id"]] = (comment, "top", rank, False)

    if plan.controversial_limit:
        controversial_submission = reddit.submission(id=submission.id)
        controversial_comments = _substantive_comments(
            controversial_submission,
            collected_at,
            sort_method="controversial",
            limit=plan.controversial_limit,
            minimum_characters=plan.minimum_characters,
        )
        for rank, comment in enumerate(controversial_comments, start=1):
            if len(selected) == plan.total_limit:
                break
            selected.setdefault(comment["reddit_id"], (comment, "controversial", rank, True))

    return list(selected.values())[: plan.total_limit]


def _submissions_for_view(reddit: praw.Reddit, view: CollectionView, limit: int) -> list[Any]:
    subreddit = reddit.subreddit(view.subreddit)
    if view.sort == "top":
        return _with_retries(
            lambda: list(subreddit.top(time_filter=view.time_filter or "all", limit=limit))
        )
    if view.sort == "new":
        return _with_retries(lambda: list(subreddit.new(limit=limit)))
    raise ValueError(f"Unsupported collection sort: {view.sort}")


def collect(
    settings: Settings,
    preflight: PreflightResult,
    profile: CollectionProfile = PRODUCTION_PROFILE,
    views: tuple[CollectionView, ...] = COLLECTION_VIEWS,
) -> None:
    """Execute a declared profile only after a successful in-process preflight."""
    if not preflight.authenticated or not preflight.read_only:
        raise RuntimeError("Collection refused: authenticated read-only preflight did not pass")
    checked_subreddits = {name.casefold() for name in preflight.accessible_subreddits}
    required_subreddits = {view.subreddit.casefold() for view in views}
    if not required_subreddits.issubset(checked_subreddits):
        raise RuntimeError("Collection refused: preflight did not verify every requested subreddit")

    initialize_database(settings.db_path)
    reddit = preflight.reddit
    started = utc_iso()

    with connect(settings.db_path) as connection:
        run_id = connection.execute(
            """INSERT INTO collection_runs (started_at_utc, status, plan_name)
               VALUES (?, 'running', ?)""",
            (started, f"fall_2026_marketing_listening_v1:{profile.name}"),
        ).lastrowid

        try:
            for view in views:
                requested_limit = profile.post_limit_per_view
                LOGGER.info("Collecting r/%s view=%s", view.subreddit, view.key)
                fetched_at = utc_iso()
                view_run_id = connection.execute(
                    """INSERT INTO collection_view_runs (
                           collection_run_id, subreddit, sort_method, time_filter,
                           limit_requested, comment_limit_requested, fetched_at_utc, status
                       ) VALUES (?, ?, ?, ?, ?, ?, ?, 'running')""",
                    (
                        run_id,
                        view.subreddit,
                        view.sort,
                        view.time_filter,
                        requested_limit,
                        profile.comment_plan.total_limit,
                        fetched_at,
                    ),
                ).lastrowid
                try:
                    submissions = _submissions_for_view(reddit, view, requested_limit)
                    for position, submission in enumerate(submissions, start=1):
                        collected_at = utc_iso()
                        post = _post_record(submission, collected_at)
                        upsert_post(connection, post)
                        record_post_observation(connection, view_run_id, post, position)
                        comment_sample = _comment_sample(
                            reddit, submission, collected_at, profile.comment_plan
                        )
                        upsert_comments(connection, (item[0] for item in comment_sample))
                        for comment, selection_method, rank, is_contrarian in comment_sample:
                            record_comment_observation(
                                connection,
                                view_run_id,
                                comment,
                                selection_method,
                                rank,
                                is_contrarian,
                            )
                        connection.commit()
                except Exception as exc:
                    connection.execute(
                        """UPDATE collection_view_runs
                           SET finished_at_utc = ?, status = 'failed', error_message = ?
                           WHERE id = ?""",
                        (utc_iso(), type(exc).__name__, view_run_id),
                    )
                    connection.commit()
                    raise
                connection.execute(
                    """UPDATE collection_view_runs
                       SET finished_at_utc = ?, status = 'completed', posts_returned = ?,
                           listing_cap_hit = ?
                       WHERE id = ?""",
                    (
                        utc_iso(),
                        len(submissions),
                        int(len(submissions) >= requested_limit),
                        view_run_id,
                    ),
                )
                connection.commit()
            connection.execute(
                "UPDATE collection_runs SET finished_at_utc = ?, status = 'completed' WHERE id = ?",
                (utc_iso(), run_id),
            )
            connection.commit()
        except Exception as exc:
            connection.execute(
                """UPDATE collection_runs
                   SET finished_at_utc = ?, status = 'failed', error_message = ?
                   WHERE id = ?""",
                (utc_iso(), type(exc).__name__, run_id),
            )
            connection.commit()
            LOGGER.exception("Collection failed")
            raise

"""Declarative collection plan for the Fall 2026 marketing-listening corpus."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CommentPlan:
    """Comment sampling remains within the 20-comment per-post ceiling."""

    top_limit: int = 15
    controversial_limit: int = 5
    total_limit: int = 20
    minimum_characters: int = 40


@dataclass(frozen=True)
class CollectionView:
    subreddit: str
    sort: str
    time_filter: str | None
    post_limit: int = 200

    @property
    def key(self) -> str:
        time_label = self.time_filter or "none"
        return f"{self.subreddit}:{self.sort}:{time_label}"


@dataclass(frozen=True)
class CollectionProfile:
    name: str
    post_limit_per_view: int
    comment_plan: CommentPlan


SUBREDDITS = (
    "marketing",
    "DigitalMarketing",
    "SEO",
    "PPC",
    "socialmedia",
    "advertising",
    "smallbusiness",
    "Entrepreneur",
)

COLLECTION_VIEWS = tuple(
    view
    for subreddit in SUBREDDITS
    for view in (
        CollectionView(subreddit=subreddit, sort="top", time_filter="year"),
        CollectionView(subreddit=subreddit, sort="new", time_filter=None),
    )
)

COMMENT_PLAN = CommentPlan()

PRODUCTION_PROFILE = CollectionProfile(
    name="production",
    post_limit_per_view=200,
    comment_plan=COMMENT_PLAN,
)

LIVE_TEST_PROFILE = CollectionProfile(
    name="live-test",
    post_limit_per_view=5,
    comment_plan=CommentPlan(
        top_limit=4,
        controversial_limit=1,
        total_limit=5,
        minimum_characters=40,
    ),
)

COLLECTION_PROFILES = {
    profile.name: profile for profile in (LIVE_TEST_PROFILE, PRODUCTION_PROFILE)
}


def get_collection_profile(name: str) -> CollectionProfile:
    try:
        return COLLECTION_PROFILES[name]
    except KeyError as exc:
        available = ", ".join(sorted(COLLECTION_PROFILES))
        raise ValueError(f"Unknown collection profile {name!r}; choose from {available}") from exc

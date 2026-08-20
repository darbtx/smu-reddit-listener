"""Authenticated read-only checks that must pass before collection can begin."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Iterable

from .collection_plan import SUBREDDITS

if TYPE_CHECKING:
    from .config import Settings


class PreflightError(RuntimeError):
    """Raised when live access is not safe and ready for collection."""


@dataclass(frozen=True)
class PreflightResult:
    authenticated: bool
    read_only: bool
    accessible_subreddits: tuple[str, ...]
    rate_limit_remaining: float
    rate_limit_used: int
    rate_limit_reset_timestamp: float
    reddit: Any = field(repr=False, compare=False)


def _read_rate_limits(reddit: Any) -> tuple[float, int, float]:
    limits = reddit.auth.limits
    required = ("remaining", "used", "reset_timestamp")
    missing = [key for key in required if limits.get(key) is None]
    if missing:
        raise PreflightError(
            "Reddit responded, but rate-limit headers were not readable: "
            + ", ".join(missing)
        )
    return float(limits["remaining"]), int(limits["used"]), float(limits["reset_timestamp"])


def _validate_subreddit_results(
    requested: Iterable[str], returned_subreddits: Iterable[Any]
) -> tuple[str, ...]:
    requested_names = tuple(requested)
    returned = {
        str(subreddit.display_name).casefold(): str(subreddit.display_name)
        for subreddit in returned_subreddits
    }
    missing = [name for name in requested_names if name.casefold() not in returned]
    if missing:
        raise PreflightError(
            "Reddit authentication succeeded, but these subreddits were unavailable: "
            + ", ".join(f"r/{name}" for name in missing)
        )
    return tuple(returned[name.casefold()] for name in requested_names)


def run_preflight(
    settings: "Settings",
    subreddits: tuple[str, ...] = SUBREDDITS,
) -> PreflightResult:
    """Make minimal authenticated reads; never fetch a post or comment listing."""
    from .collector import _with_retries, build_reddit

    reddit = build_reddit(settings)
    if reddit.read_only is not True:
        raise PreflightError("Collector must use application-only read-only authentication")

    # reddit.info batches the eight subreddit metadata lookups into a single request.
    # A successful response proves the OAuth client credentials were accepted and
    # verifies access without requesting any post or comment listing.
    returned = _with_retries(lambda: list(reddit.info(subreddits=subreddits)))
    accessible = _validate_subreddit_results(subreddits, returned)
    remaining, used, reset_timestamp = _read_rate_limits(reddit)
    return PreflightResult(
        authenticated=True,
        read_only=True,
        accessible_subreddits=accessible,
        rate_limit_remaining=remaining,
        rate_limit_used=used,
        rate_limit_reset_timestamp=reset_timestamp,
        reddit=reddit,
    )

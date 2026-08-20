import unittest

from reddit_research.collection_plan import SUBREDDITS
from reddit_research.preflight import (
    PreflightError,
    _read_rate_limits,
    _validate_subreddit_results,
)


class FakeSubreddit:
    def __init__(self, display_name):
        self.display_name = display_name


class FakeAuth:
    def __init__(self, limits):
        self.limits = limits


class FakeReddit:
    def __init__(self, limits):
        self.auth = FakeAuth(limits)


class PreflightTests(unittest.TestCase):
    def test_all_subreddits_must_be_returned(self):
        returned = [FakeSubreddit(name) for name in SUBREDDITS]
        self.assertEqual(_validate_subreddit_results(SUBREDDITS, returned), SUBREDDITS)
        with self.assertRaises(PreflightError):
            _validate_subreddit_results(SUBREDDITS, returned[:-1])

    def test_rate_limit_fields_must_be_readable(self):
        reddit = FakeReddit({"remaining": 99.0, "used": 1, "reset_timestamp": 123.0})
        self.assertEqual(_read_rate_limits(reddit), (99.0, 1, 123.0))
        with self.assertRaises(PreflightError):
            _read_rate_limits(FakeReddit({"remaining": None}))


if __name__ == "__main__":
    unittest.main()


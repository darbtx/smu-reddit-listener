"""Small command-line interface for non-programmer-friendly operation."""

from __future__ import annotations

import argparse
from pathlib import Path

from .collection_plan import COLLECTION_PROFILES, COLLECTION_VIEWS, COMMENT_PLAN
from .database import export_csv, initialize_database


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Fall 2026 marketing-listening collector")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("init-db", help="Create the empty SQLite database (no Reddit API call)")

    collect_parser = subparsers.add_parser(
        "collect", help="Run preflight, then collect from Reddit using OAuth credentials"
    )
    collect_parser.add_argument(
        "--profile",
        choices=sorted(COLLECTION_PROFILES),
        required=True,
        help="Use the five-post live test or the full production limits",
    )

    subparsers.add_parser(
        "preflight",
        help="Check credentials, authentication, rate limits, and subreddit access only",
    )

    subparsers.add_parser("export", help="Export posts.csv and comments.csv from SQLite")
    subparsers.add_parser("show-plan", help="Show the collection plan (no Reddit API call)")
    fixture_parser = subparsers.add_parser(
        "analyze-fixture", help="Generate reports from invented fixture data (no Reddit API call)"
    )
    fixture_parser.add_argument(
        "--fixture",
        type=Path,
        default=Path("tests/fixtures/synthetic_corpus.json"),
        help="Synthetic JSON corpus",
    )
    fixture_parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("outputs/synthetic_analysis"),
        help="Directory for synthetic reports",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.command == "show-plan":
        for view in COLLECTION_VIEWS:
            time_label = view.time_filter or "not applicable"
            print(f"r/{view.subreddit}: sort={view.sort}, time={time_label}, posts={view.post_limit}")
        print(
            f"Comments per post: {COMMENT_PLAN.top_limit} top + up to "
            f"{COMMENT_PLAN.controversial_limit} controversial candidates; "
            f"maximum {COMMENT_PLAN.total_limit}"
        )
        for profile in COLLECTION_PROFILES.values():
            print(
                f"Profile {profile.name}: posts_per_view={profile.post_limit_per_view}, "
                f"comments_per_post={profile.comment_plan.total_limit}"
            )
    elif args.command == "analyze-fixture":
        from .analysis import analyze_synthetic_fixture
        from .reporting import generate_reports

        fixture_path = args.fixture.resolve()
        output_dir = args.output_dir.resolve()
        result = analyze_synthetic_fixture(fixture_path)
        artifacts = generate_reports(result, output_dir)
        print(f"Synthetic analysis complete: {artifacts.synthesis_path}")
        print(f"Generated {len(artifacts.dossier_paths)} subreddit dossiers")
    else:
        from .config import Settings

        settings = Settings.from_env(
            require_credentials=args.command in {"collect", "preflight"}
        )
        if args.command == "init-db":
            initialize_database(settings.db_path)
            print(f"Created database: {settings.db_path}")
            return
        if args.command == "export":
            initialize_database(settings.db_path)
            posts_path, comments_path = export_csv(settings.db_path, settings.export_dir)
            print(f"Exported: {posts_path}")
            print(f"Exported: {comments_path}")
            return

        from .collector import collect, configure_logging
        from .preflight import run_preflight

        configure_logging(settings.log_path)
        print("Preflight: credential fields are present and approval flag is true")
        preflight = run_preflight(settings)
        print("Preflight: application-only read-only authentication succeeded")
        print(
            "Preflight: subreddit access succeeded for "
            + ", ".join(f"r/{name}" for name in preflight.accessible_subreddits)
        )
        print(
            "Preflight: rate limits readable "
            f"(remaining={preflight.rate_limit_remaining:g}, used={preflight.rate_limit_used}, "
            f"reset_timestamp={preflight.rate_limit_reset_timestamp:g})"
        )
        if args.command == "preflight":
            print("Preflight passed. No post or comment listing was collected.")
            return

        profile = COLLECTION_PROFILES[args.profile]
        print(
            f"Preflight passed. Starting profile={profile.name}, "
            f"posts_per_view={profile.post_limit_per_view}, "
            f"comments_per_post={profile.comment_plan.total_limit}"
        )
        collect(settings, preflight=preflight, profile=profile)
        posts_path, comments_path = export_csv(settings.db_path, settings.export_dir)
        print(f"Collection complete. CSV files: {posts_path}, {comments_path}")


if __name__ == "__main__":
    main()

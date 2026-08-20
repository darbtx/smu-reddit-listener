"""Generate auditable Markdown and CSV reports from structured analysis results."""

from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from .analysis import AnalysisResult, EvidenceItem, EvidenceMatch
from .collection_plan import SUBREDDITS
from .taxonomy import TAXONOMY


SYNTHETIC_WARNING = (
    "**Synthetic development output:** every passage and count below comes from invented "
    "test fixtures. Nothing here is evidence about Reddit communities or digital marketing."
)


@dataclass(frozen=True)
class ReportArtifacts:
    dossier_paths: tuple[Path, ...]
    synthesis_path: Path
    ranked_problems_path: Path
    matches_path: Path
    results_path: Path


def _group_matches(matches: Iterable[EvidenceMatch]) -> dict[str, list[EvidenceMatch]]:
    grouped: dict[str, list[EvidenceMatch]] = defaultdict(list)
    for match in matches:
        grouped[match.pattern_name].append(match)
    return dict(grouped)


def _pattern_stats(matches: Iterable[EvidenceMatch]) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for pattern_name, pattern_matches in _group_matches(matches).items():
        first = pattern_matches[0]
        role_counts = Counter(
            role for match in pattern_matches for role in match.problem_solution_roles
        )
        rows.append(
            {
                "section_name": first.section_name,
                "section_title": first.section_title,
                "pattern_name": pattern_name,
                "pattern_title": first.pattern_title,
                "mentions": len({match.evidence_id for match in pattern_matches}),
                "threads": len({match.post_id for match in pattern_matches}),
                "subreddits": len({match.subreddit for match in pattern_matches}),
                "post_mentions": len(
                    {match.evidence_id for match in pattern_matches if match.source_type == "post"}
                ),
                "comment_mentions": len(
                    {match.evidence_id for match in pattern_matches if match.source_type == "comment"}
                ),
                "problem": role_counts["problem"],
                "frustration": role_counts["frustration"],
                "question": role_counts["question_about_problem"],
                "attempted": role_counts["attempted_solution"],
                "recommended": role_counts["recommended_solution"],
                "successful": role_counts["solution_reported_successful"],
                "unsuccessful": role_counts["solution_reported_unsuccessful"],
                "warning": role_counts["solution_tradeoff_or_warning"],
                "contrarian": sum("contrarian" in match.stances for match in pattern_matches),
            }
        )
    return sorted(
        rows,
        key=lambda row: (
            -int(row["mentions"]),
            -int(row["threads"]),
            str(row["pattern_title"]),
        ),
    )


def _is_rankable_problem(row: dict[str, object]) -> bool:
    pattern_name = str(row["pattern_name"])
    positive_or_tactical = {"ai_opportunity", "tool_love"}
    return (
        int(row["problem"]) > 0
        and pattern_name not in positive_or_tactical
        and not pattern_name.endswith("_tactic")
    )


def _redact(text: str) -> str:
    text = re.sub(r"(?i)\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b", "[email]", text)
    text = re.sub(r"(?i)(?:https?://|www\.)\S+", "[link]", text)
    text = re.sub(r"(?i)(?<!\w)/?u/[a-z0-9_-]+", "[person]", text)
    text = re.sub(r"(?<!\w)@[a-zA-Z0-9_]{2,}", "[person]", text)
    return re.sub(r"\s+", " ", text).strip()


def anonymized_excerpt(item: EvidenceItem, signals: tuple[str, ...] = (), limit: int = 220) -> str:
    passages = [part.strip() for part in re.split(r"(?<=[.!?])\s+|\n+", item.text) if part.strip()]
    selected = passages[0] if passages else item.text
    for passage in passages:
        normalized = passage.casefold()
        if any(signal.casefold() in normalized for signal in signals):
            selected = passage
            break
    selected = _redact(selected)
    if len(selected) > limit:
        selected = selected[: limit - 1].rstrip() + "…"
    return selected


def _evidence_lookup(result: AnalysisResult) -> dict[str, EvidenceItem]:
    return {item.evidence_id: item for item in result.evidence}


def _role_table(rows: list[dict[str, object]]) -> str:
    lines = [
        "| Pattern | Problem | Frustration | Question | Tried | Recommended | Worked | Failed | Warning |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            f"| {row['pattern_title']} | {row['problem']} | {row['frustration']} | "
            f"{row['question']} | {row['attempted']} | {row['recommended']} | "
            f"{row['successful']} | {row['unsuccessful']} | {row['warning']} |"
        )
    return "\n".join(lines)


def _render_dossier(result: AnalysisResult, subreddit: str) -> str:
    evidence = [item for item in result.evidence if item.subreddit == subreddit]
    matches = [match for match in result.matches if match.subreddit == subreddit]
    lookup = _evidence_lookup(result)
    stats = _pattern_stats(matches)
    views = Counter(
        view
        for item in evidence
        if item.source_type == "post"
        for view in item.views
    )

    lines = [
        f"# r/{subreddit} Evidence Dossier — Synthetic Fixture",
        "",
        SYNTHETIC_WARNING,
        "",
        "## Coverage",
        "",
        f"- Posts: {sum(item.source_type == 'post' for item in evidence)}",
        f"- Comments: {sum(item.source_type == 'comment' for item in evidence)}",
        f"- Evidence passages with one or more theme matches: {len({match.evidence_id for match in matches})}",
        f"- Theme-match records: {len(matches)}",
        f"- Fixture views represented: {', '.join(f'{view} ({count})' for view, count in sorted(views.items())) or 'none'}",
        "",
        "## Ranked theme candidates",
        "",
        "| Rank | Theme | Mentions | Threads | Posts | Comments | Contrarian |",
        "|---:|---|---:|---:|---:|---:|---:|",
    ]
    for rank, row in enumerate(stats, start=1):
        lines.append(
            f"| {rank} | {row['pattern_title']} | {row['mentions']} | {row['threads']} | "
            f"{row['post_mentions']} | {row['comment_mentions']} | {row['contrarian']} |"
        )

    lines.extend(["", "## Problems, frustrations, and solutions by category", ""])
    for section in TAXONOMY:
        section_rows = [row for row in stats if row["section_name"] == section.name]
        if not section_rows:
            continue
        lines.extend([f"### {section.title}", "", _role_table(section_rows), ""])

    lines.extend(["## Representative anonymized language", ""])
    for row in stats[:10]:
        candidates = [match for match in matches if match.pattern_name == row["pattern_name"]]
        candidates.sort(key=lambda match: (-match.score, match.evidence_id))
        if not candidates:
            continue
        candidate = candidates[0]
        excerpt = anonymized_excerpt(lookup[candidate.evidence_id], candidate.matched_signals)
        lines.append(f"- **{row['pattern_title']}:** “{excerpt}”")

    contrarian = [match for match in matches if "contrarian" in match.stances]
    lines.extend(["", "## Contrarian viewpoints", ""])
    seen_contrarian: set[str] = set()
    for match in sorted(contrarian, key=lambda item: -item.score):
        if match.evidence_id in seen_contrarian:
            continue
        seen_contrarian.add(match.evidence_id)
        lines.append(
            f"- “{anonymized_excerpt(lookup[match.evidence_id], match.matched_signals)}” "
            f"— candidate themes: {', '.join(sorted({item.pattern_title for item in contrarian if item.evidence_id == match.evidence_id}))}"
        )
    if not seen_contrarian:
        lines.append("- No textually explicit contrarian candidate in this fixture subset.")

    matched_evidence = {match.evidence_id for match in matches}
    unmatched = sorted(
        (item for item in evidence if item.evidence_id not in matched_evidence),
        key=lambda item: -item.score,
    )
    lines.extend(["", "## Unmatched evidence for taxonomy-gap review", ""])
    if unmatched:
        for item in unmatched[:5]:
            lines.append(f"- Score {item.score}: “{anonymized_excerpt(item)}”")
    else:
        lines.append("- Every fixture passage matched at least one topic candidate.")

    lines.extend(
        [
            "",
            "## Method note",
            "",
            "Matches are literal heuristic candidates, not validated findings. A mention is one matched "
            "post-or-comment passage; a thread count deduplicates all passages belonging to the same post. "
            "Problem and solution roles are multi-label. Real-data reporting will require manual review of "
            "high-impact matches and unmatched high-score passages.",
            "",
        ]
    )
    return "\n".join(lines)


CURRICULUM_RECOMMENDATIONS = (
    (
        {"attribution_ambiguity", "incrementality", "vanity_metrics"},
        "Teach platform-reported attribution separately from causal incrementality and business outcomes.",
    ),
    (
        {"platform_automation_loss_of_control", "audience_targeting_degradation"},
        "Teach students how automated ad systems depend on conversion-signal quality, creative inputs, and guardrails.",
    ),
    (
        {"zero_click_search", "ai_search_visibility"},
        "Expand SEO beyond rankings to zero-click discovery, generated answers, citations, and demand capture outside the website.",
    ),
    (
        {"generic_ai_content", "ai_workflow_automation", "brand_differentiation"},
        "Teach AI-assisted production together with source verification, distinctive positioning, distribution, and human editorial judgment.",
    ),
    (
        {"tool_cost_and_sprawl", "budget_constraint", "time_and_bandwidth"},
        "Make resource-constrained stack design and channel prioritization part of campaign planning.",
    ),
    (
        {"agency_client_expectations", "agency_trust_and_reporting", "messaging_inconsistency"},
        "Include briefing, expectation setting, scope, reporting transparency, and agency/client accountability.",
    ),
)


TEXTBOOK_GAPS = (
    (
        {"attribution_ambiguity", "incrementality"},
        "A clean dashboard does not resolve causality; platform attribution and incrementality answer different questions.",
    ),
    (
        {"zero_click_search", "ai_search_visibility"},
        "Search visibility increasingly includes answers and citations that may not produce a conventional organic click.",
    ),
    (
        {"platform_automation_loss_of_control"},
        "Paid-media work increasingly means governing opaque automation instead of manually controlling every targeting and bidding decision.",
    ),
    (
        {"generic_ai_content", "distribution_gap"},
        "AI can remove production scarcity without solving differentiation, trust, or distribution.",
    ),
    (
        {"tool_cost_and_sprawl", "strategic_prioritization"},
        "More tools and more channel activity can make a constrained marketing system worse rather than more capable.",
    ),
)


def _render_synthesis(result: AnalysisResult, dossier_paths: tuple[Path, ...]) -> str:
    lookup = _evidence_lookup(result)
    stats = _pattern_stats(result.matches)
    observed_patterns = {str(row["pattern_name"]) for row in stats}
    problem_rows = [row for row in stats if _is_rankable_problem(row)]
    problem_rows.sort(
        key=lambda row: (-int(row["problem"]), -int(row["threads"]), str(row["pattern_title"]))
    )

    lines = [
        "# Cross-Subreddit Digital Marketing Synthesis — Synthetic Fixture",
        "",
        SYNTHETIC_WARNING,
        "",
        "## 1. Evidence dossier index",
        "",
    ]
    for path in dossier_paths:
        lines.append(f"- `{path.name}`")

    lines.extend(
        [
            "",
            "## 2. Cross-subreddit overview",
            "",
            f"The fixture contains {sum(item.source_type == 'post' for item in result.evidence)} invented posts, "
            f"{sum(item.source_type == 'comment' for item in result.evidence)} invented comments, "
            f"{len(result.matches)} theme-match records, and {len(observed_patterns)} distinct matched patterns.",
            "",
            "## 3. Ranked list of common digital-marketing problems",
            "",
            "| Rank | Problem candidate | Problem passages | All mentions | Threads | Communities |",
            "|---:|---|---:|---:|---:|---:|",
        ]
    )
    for rank, row in enumerate(problem_rows, start=1):
        lines.append(
            f"| {rank} | {row['pattern_title']} | {row['problem']} | {row['mentions']} | "
            f"{row['threads']} | {row['subreddits']} |"
        )

    lines.extend(
        [
            "",
            "## 4. Differences among practitioners, agencies, and owners",
            "",
            "Only passages that explicitly self-identify a work context are assigned one. Unknown context is retained rather than inferred.",
            "",
            "| Work context | Matched passages | Problem-theme mentions | Leading problem candidates |",
            "|---|---:|---:|---|",
        ]
    )
    contexts = (
        "in_house_practitioner",
        "agency",
        "small_business_owner",
        "entrepreneur_or_founder",
        "student_or_beginner",
        "unknown",
    )
    for context in contexts:
        context_matches = [match for match in result.matches if context in match.work_contexts]
        context_problems = [match for match in context_matches if "problem" in match.problem_solution_roles]
        leaders = Counter(match.pattern_title for match in context_problems).most_common(3)
        lines.append(
            f"| {context.replace('_', ' ').title()} | {len({item.evidence_id for item in context_matches})} | "
            f"{len(context_problems)} | {', '.join(f'{name} ({count})' for name, count in leaders) or 'none'} |"
        )

    lines.extend(["", "## 5. Emerging curriculum issues", ""])
    for trigger_patterns, recommendation in CURRICULUM_RECOMMENDATIONS:
        present = sorted(trigger_patterns & observed_patterns)
        if present:
            lines.append(f"- {recommendation} Fixture triggers: `{', '.join(present)}`.")

    lines.extend(["", "## 6. Representative anonymized language", ""])
    for row in problem_rows[:12]:
        candidates = [
            match
            for match in result.matches
            if match.pattern_name == row["pattern_name"] and "problem" in match.problem_solution_roles
        ]
        candidates.sort(key=lambda match: (-match.score, match.evidence_id))
        if candidates:
            match = candidates[0]
            lines.append(
                f"- **{row['pattern_title']}:** “{anonymized_excerpt(lookup[match.evidence_id], match.matched_signals)}”"
            )

    lines.extend(
        [
            "",
            "## 7. What students need to understand that textbooks may be behind on",
            "",
        ]
    )
    for trigger_patterns, gap in TEXTBOOK_GAPS:
        present = sorted(trigger_patterns & observed_patterns)
        if present:
            lines.append(f"- {gap} Fixture triggers: `{', '.join(present)}`.")

    changed_matches = [
        match
        for match in result.matches
        if {"no_longer_working", "emerging_tactic", "reported_outcome"} & set(match.stances)
    ]
    lines.extend(
        [
            "",
            "## 8. What changed in digital marketing in 2026",
            "",
            "These are change claims found in the invented fixture, not historical proof. Real-data claims will be phrased as practitioner reports unless supported by an external comparison.",
            "",
        ]
    )
    seen_change: set[str] = set()
    for match in sorted(changed_matches, key=lambda item: -item.score):
        if match.evidence_id in seen_change:
            continue
        seen_change.add(match.evidence_id)
        labels = sorted(
            {label for label in match.stances if label in {"no_longer_working", "emerging_tactic", "reported_outcome"}}
        )
        lines.append(
            f"- **{', '.join(label.replace('_', ' ') for label in labels)}:** “"
            f"{anonymized_excerpt(lookup[match.evidence_id], match.matched_signals)}”"
        )

    role_counts = Counter(
        role for match in result.matches for role in match.problem_solution_roles
    )
    lines.extend(
        [
            "",
            "## 9. Quantitative support",
            "",
            "| Metric | Count |",
            "|---|---:|",
            f"| Invented posts | {sum(item.source_type == 'post' for item in result.evidence)} |",
            f"| Invented comments | {sum(item.source_type == 'comment' for item in result.evidence)} |",
            f"| Unique matched passages | {len({match.evidence_id for match in result.matches})} |",
            f"| Theme-match records | {len(result.matches)} |",
            f"| Distinct matched patterns | {len(observed_patterns)} |",
            f"| Problem-role matches | {role_counts['problem']} |",
            f"| Frustration-role matches | {role_counts['frustration']} |",
            f"| Attempted-solution matches | {role_counts['attempted_solution']} |",
            f"| Recommended-solution matches | {role_counts['recommended_solution']} |",
            f"| Reported-success matches | {role_counts['solution_reported_successful']} |",
            f"| Reported-failure matches | {role_counts['solution_reported_unsuccessful']} |",
            "",
            "Role totals count pattern-passage matches, not unique people or community prevalence. The ranked CSV preserves the component counts.",
            "",
            "## 10. Contrarian viewpoints",
            "",
        ]
    )
    contrarian_evidence = sorted(
        {match.evidence_id for match in result.matches if "contrarian" in match.stances},
        key=lambda evidence_id: -lookup[evidence_id].score,
    )
    for evidence_id in contrarian_evidence:
        candidate_themes = sorted(
            {match.pattern_title for match in result.matches if match.evidence_id == evidence_id}
        )
        lines.append(
            f"- “{anonymized_excerpt(lookup[evidence_id])}” — candidate themes: {', '.join(candidate_themes)}"
        )
    if not contrarian_evidence:
        lines.append("- No explicit dissent matched in this fixture.")

    lines.extend(
        [
            "",
            "## Interpretation guardrail",
            "",
            "This output validates pipeline behavior only. It must not be presented as a description of Reddit, practitioners, agencies, owners, or the 2026 market.",
            "",
        ]
    )
    return "\n".join(lines)


def _write_ranked_csv(path: Path, result: AnalysisResult) -> None:
    fieldnames = [
        "rank",
        "section_name",
        "pattern_name",
        "pattern_title",
        "problem_passages",
        "all_mentions",
        "unique_threads",
        "unique_subreddits",
        "frustration_matches",
        "attempted_solution_matches",
        "recommended_solution_matches",
        "reported_success_matches",
        "reported_failure_matches",
        "contrarian_matches",
    ]
    rows = [row for row in _pattern_stats(result.matches) if _is_rankable_problem(row)]
    rows.sort(key=lambda row: (-int(row["problem"]), -int(row["threads"]), str(row["pattern_title"])))
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for rank, row in enumerate(rows, start=1):
            writer.writerow(
                {
                    "rank": rank,
                    "section_name": row["section_name"],
                    "pattern_name": row["pattern_name"],
                    "pattern_title": row["pattern_title"],
                    "problem_passages": row["problem"],
                    "all_mentions": row["mentions"],
                    "unique_threads": row["threads"],
                    "unique_subreddits": row["subreddits"],
                    "frustration_matches": row["frustration"],
                    "attempted_solution_matches": row["attempted"],
                    "recommended_solution_matches": row["recommended"],
                    "reported_success_matches": row["successful"],
                    "reported_failure_matches": row["unsuccessful"],
                    "contrarian_matches": row["contrarian"],
                }
            )


def _write_matches_csv(path: Path, result: AnalysisResult) -> None:
    fieldnames = [
        "evidence_id",
        "post_id",
        "subreddit",
        "source_type",
        "section_name",
        "pattern_name",
        "pattern_title",
        "matched_signals",
        "stances",
        "problem_solution_roles",
        "evidence_types",
        "work_contexts",
        "created_utc",
        "score",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for match in result.matches:
            row = {name: getattr(match, name) for name in fieldnames}
            for name in (
                "matched_signals",
                "stances",
                "problem_solution_roles",
                "evidence_types",
                "work_contexts",
            ):
                row[name] = " | ".join(row[name])
            writer.writerow(row)


def generate_reports(result: AnalysisResult, output_dir: Path) -> ReportArtifacts:
    output_dir.mkdir(parents=True, exist_ok=True)
    dossier_dir = output_dir / "dossiers"
    dossier_dir.mkdir(parents=True, exist_ok=True)

    dossier_paths: list[Path] = []
    for subreddit in SUBREDDITS:
        path = dossier_dir / f"{subreddit}_synthetic_dossier.md"
        path.write_text(_render_dossier(result, subreddit), encoding="utf-8")
        dossier_paths.append(path)

    synthesis_path = output_dir / "cross_subreddit_synthesis.md"
    synthesis_path.write_text(
        _render_synthesis(result, tuple(dossier_paths)), encoding="utf-8"
    )
    ranked_problems_path = output_dir / "ranked_problems.csv"
    _write_ranked_csv(ranked_problems_path, result)
    matches_path = output_dir / "evidence_matches.csv"
    _write_matches_csv(matches_path, result)
    results_path = output_dir / "analysis_results.json"
    results_path.write_text(
        json.dumps(result.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return ReportArtifacts(
        dossier_paths=tuple(dossier_paths),
        synthesis_path=synthesis_path,
        ranked_problems_path=ranked_problems_path,
        matches_path=matches_path,
        results_path=results_path,
    )

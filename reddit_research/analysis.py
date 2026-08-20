"""Offline heuristic analysis for collected or synthetic Reddit corpora.

The matcher deliberately produces auditable candidates. A signal match is not a
claim that the passage is true, representative, or causally meaningful.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable

from .normalization import normalize_corpus
from .taxonomy import Pattern, TAXONOMY


@dataclass(frozen=True)
class EvidenceItem:
    evidence_id: str
    post_id: str
    subreddit: str
    source_type: str
    text: str
    created_utc: str
    score: int
    permalink: str
    views: tuple[str, ...]


@dataclass(frozen=True)
class EvidenceMatch:
    evidence_id: str
    post_id: str
    subreddit: str
    source_type: str
    section_name: str
    section_title: str
    pattern_name: str
    pattern_title: str
    matched_signals: tuple[str, ...]
    stances: tuple[str, ...]
    problem_solution_roles: tuple[str, ...]
    evidence_types: tuple[str, ...]
    work_contexts: tuple[str, ...]
    created_utc: str
    score: int


@dataclass(frozen=True)
class AnalysisResult:
    fixture_version: int
    normalized_schema_version: int
    synthetic: bool
    notice: str
    evidence: tuple[EvidenceItem, ...]
    matches: tuple[EvidenceMatch, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "fixture_version": self.fixture_version,
            "normalized_schema_version": self.normalized_schema_version,
            "synthetic": self.synthetic,
            "notice": self.notice,
            "evidence": [asdict(item) for item in self.evidence],
            "matches": [asdict(item) for item in self.matches],
        }


def load_synthetic_fixture(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("synthetic") is not True:
        raise ValueError("Offline fixture analysis requires a corpus marked synthetic=true")
    if not isinstance(payload.get("posts"), list):
        raise ValueError("Fixture must contain a posts list")
    return normalize_corpus(payload)


def build_evidence(payload: dict[str, Any]) -> tuple[EvidenceItem, ...]:
    payload = normalize_corpus(payload)
    evidence: list[EvidenceItem] = []
    seen_ids: set[str] = set()
    for post in payload["posts"]:
        post_id = str(post["reddit_id"])
        if post_id in seen_ids:
            raise ValueError(f"Duplicate synthetic post ID: {post_id}")
        seen_ids.add(post_id)
        post_text = "\n\n".join(
            part.strip() for part in (post.get("title", ""), post.get("body", "")) if part.strip()
        )
        evidence.append(
            EvidenceItem(
                evidence_id=post_id,
                post_id=post_id,
                subreddit=str(post["subreddit"]),
                source_type="post",
                text=post_text,
                created_utc=str(post["created_utc"]),
                score=int(post.get("score", 0)),
                permalink=str(post.get("permalink", "")),
                views=tuple(post.get("views", ("unknown",))),
            )
        )
        for comment in post.get("comments", []):
            comment_id = str(comment["reddit_id"])
            if comment_id in seen_ids:
                raise ValueError(f"Duplicate synthetic evidence ID: {comment_id}")
            seen_ids.add(comment_id)
            evidence.append(
                EvidenceItem(
                    evidence_id=comment_id,
                    post_id=post_id,
                    subreddit=str(post["subreddit"]),
                    source_type="comment",
                    text=str(comment.get("body", "")).strip(),
                    created_utc=str(comment.get("created_utc", post["created_utc"])),
                    score=int(comment.get("score", 0)),
                    permalink=str(comment.get("permalink", post.get("permalink", ""))),
                    views=tuple(post.get("views", ("unknown",))),
                )
            )
    return tuple(evidence)


def _normalized(text: str) -> str:
    return re.sub(r"\s+", " ", text.casefold()).strip()


def _has_phrase(text: str, phrase: str) -> bool:
    normalized_text = _normalized(text)
    normalized_phrase = _normalized(phrase)
    if not normalized_phrase:
        return False
    if re.fullmatch(r"[a-z0-9]+", normalized_phrase) and len(normalized_phrase) <= 3:
        return re.search(rf"\b{re.escape(normalized_phrase)}\b", normalized_text) is not None
    return normalized_phrase in normalized_text


def _matched_signals(text: str, pattern: Pattern) -> tuple[str, ...]:
    return tuple(signal for signal in pattern.signals if _has_phrase(text, signal))


def _contains_any(text: str, phrases: Iterable[str]) -> bool:
    return any(_has_phrase(text, phrase) for phrase in phrases)


def classify_stances(text: str) -> tuple[str, ...]:
    labels: list[str] = []
    rules = {
        "frustration": (
            "frustrated", "fed up", "struggling", "confused", "overwhelmed",
            "cannot agree", "can't afford", "keeps changing", "contradictory",
        ),
        "question": ("how do", "what are", "what should", "any advice", "why is", "which channel"),
        "no_longer_working": (
            "no longer", "stopped working", "used to work", "is dead", "vanished",
            "disappeared", "collapsed", "fell", "dropped", "does not", "did not",
        ),
        "emerging_tactic": (
            "testing", "started", "shifted", "combining", "imported", "holdout",
            "experiment", "instead of", "workflow",
        ),
        "worried": ("worried", "concerned", "afraid", "threat", "warning sign", "risk"),
        "excited": ("excited", "optimistic", "promising", "game changer", "opportunity"),
        "contrarian": (
            "unpopular opinion", "disagree", "overhyped", "actually", "not the enemy",
            "not dead", "not always", "not automatically", "is a distraction",
        ),
        "reported_outcome": (
            "increased", "decreased", "went from", "doubled", "fell", "collapsed",
            "dropped", "down", "up", "worked better", "saved hours", "did not create",
        ),
    }
    for label, phrases in rules.items():
        if _contains_any(text, phrases):
            labels.append(label)
    if "?" in text and "question" not in labels:
        labels.append("question")
    return tuple(labels)


def classify_problem_solution_roles(text: str, stances: tuple[str, ...]) -> tuple[str, ...]:
    roles: list[str] = []
    if _contains_any(
        text,
        (
            "problem", "cannot", "can't", "struggle", "collapsed", "fell", "down",
            "missing", "spam", "overwhelmed", "vanished", "disappeared", "unclear",
            "inconsistent", "does not", "did not", "doubled", "black box", "keeps changing",
        ),
    ):
        roles.append("problem")
    if "frustration" in stances:
        roles.append("frustration")
    if "question" in stances:
        roles.append("question_about_problem")
    if _contains_any(
        text,
        ("we tested", "i tested", "i am testing", "we started", "we shifted", "we combined", "we use", "we tried"),
    ):
        roles.append("attempted_solution")
    if _contains_any(
        text,
        ("fix ", "pick one", "stop reporting", "ask which", "should ", "need to", "run holdouts", "instead of"),
    ):
        roles.append("recommended_solution")
    if _contains_any(text, ("worked better", "increased", "improved", "saved hours", "successful")):
        roles.append("solution_reported_successful")
    if _contains_any(
        text,
        ("didn't work", "did not work", "does not fix", "nobody cared", "still missing", "failed"),
    ):
        roles.append("solution_reported_unsuccessful")
    explicit_warning = _contains_any(
        text, ("warning sign", "not automatically", "not the enemy", "distraction", "tradeoff")
    )
    solution_roles = {
        "attempted_solution",
        "recommended_solution",
        "solution_reported_successful",
        "solution_reported_unsuccessful",
    }
    if explicit_warning or (_has_phrase(text, "but") and solution_roles.intersection(roles)):
        roles.append("solution_tradeoff_or_warning")
    if not roles:
        roles.append("unclear")
    return tuple(roles)


def classify_evidence_types(
    text: str, stances: tuple[str, ...], roles: tuple[str, ...]
) -> tuple[str, ...]:
    labels: list[str] = []
    if "problem" in roles:
        labels.append("problem_statement")
    if "question" in stances:
        labels.append("question")
    if any(role in roles for role in ("attempted_solution", "recommended_solution")):
        labels.append("tactic_or_workaround")
    if "reported_outcome" in stances:
        labels.append("reported_outcome")
    if _contains_any(text, ("tool", "platform", "subscription", "dashboard", "crm")):
        labels.append("tool_evaluation")
    if _contains_any(text, ("will ", "future", "going to", "expect ")):
        labels.append("prediction")
    if "contrarian" in stances:
        labels.append("objection_or_dissent")
    return tuple(labels)


def classify_work_context(text: str) -> tuple[str, ...]:
    normalized = _normalized(text)
    rules = (
        ("small_business_owner", ("i run the business", "my small business", "as a small business owner")),
        ("entrepreneur_or_founder", ("as a founder", "i founded", "our startup", "my startup")),
        ("agency", ("at our agency", "my agency", "our agency", "we are an agency", "we're an agency")),
        ("in_house_practitioner", ("in-house", "in house", "our internal marketing team")),
        ("student_or_beginner", ("i am a student", "i'm a student", "new to marketing", "beginner")),
    )
    labels = [label for label, phrases in rules if any(phrase in normalized for phrase in phrases)]
    return tuple(labels or ("unknown",))


def analyze_payload(payload: dict[str, Any]) -> AnalysisResult:
    payload = normalize_corpus(payload)
    evidence = build_evidence(payload)
    matches: list[EvidenceMatch] = []
    for item in evidence:
        stances = classify_stances(item.text)
        roles = classify_problem_solution_roles(item.text, stances)
        evidence_types = classify_evidence_types(item.text, stances, roles)
        contexts = classify_work_context(item.text)
        for section in TAXONOMY:
            for taxonomy_pattern in section.patterns:
                signals = _matched_signals(item.text, taxonomy_pattern)
                if not signals:
                    continue
                matches.append(
                    EvidenceMatch(
                        evidence_id=item.evidence_id,
                        post_id=item.post_id,
                        subreddit=item.subreddit,
                        source_type=item.source_type,
                        section_name=section.name,
                        section_title=section.title,
                        pattern_name=taxonomy_pattern.name,
                        pattern_title=taxonomy_pattern.title,
                        matched_signals=signals,
                        stances=stances,
                        problem_solution_roles=roles,
                        evidence_types=evidence_types,
                        work_contexts=contexts,
                        created_utc=item.created_utc,
                        score=item.score,
                    )
                )
    return AnalysisResult(
        fixture_version=int(payload.get("source_version", 0)),
        normalized_schema_version=int(payload["normalized_schema_version"]),
        synthetic=bool(payload.get("synthetic")),
        notice=str(payload.get("notice", "")),
        evidence=evidence,
        matches=tuple(matches),
    )


def analyze_synthetic_fixture(path: Path) -> AnalysisResult:
    return analyze_payload(load_synthetic_fixture(path))

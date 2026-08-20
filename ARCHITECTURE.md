# Fall 2026 Marketing-Listening Architecture

This document defines the architecture approved for the project. The pattern matcher, role classifier, dossier renderer, ranking engine, and synthesis generator are implemented for offline synthetic-fixture testing. They have not been run on Reddit data.

## Design constraints

- No live Reddit request until approved OAuth access is available.
- Use only public posts and comments from the eight configured communities.
- Never collect usernames, profiles, or private content.
- Preserve Reddit IDs only for deduplication and deletion reconciliation.
- Collect no more than 200 posts per subreddit/view and 20 substantive comments per post.
- Treat heuristic matches as candidates, not conclusions.
- Report both occurrence counts and unique-source counts so repeated words in one long post do not masquerade as broad prevalence.
- Keep consensus evidence and contrarian evidence visible separately.

## Collection matrix

`reddit_research.collection_plan` declares 16 views: `top/year` and `new` for each target subreddit. The comment plan reserves 15 positions for top comments and 5 for controversial-sort candidates, deduplicated to a hard maximum of 20 substantive comments per post.

Two named profiles use that same 16-view matrix:

| Profile | Posts per view | Comments per post | Comment mix |
|---|---:|---:|---|
| `live-test` | 5 | 5 | 4 top + up to 1 controversial candidate |
| `production` | 200 | 20 | 15 top + up to 5 controversial candidates |

The collection command always runs an in-process preflight before initializing or writing the collection database. Preflight verifies that credential fields exist, the explicit approval flag is true, application-only read-only OAuth succeeds, all eight subreddit metadata records are accessible, and PRAW populated the rate-limit headers. Preflight requests subreddit metadata only; it does not request post or comment listings.

## Canonical normalized corpus

Synthetic fixtures and authenticated SQLite collections both pass through `reddit_research.normalization.normalize_corpus`. The analyzer therefore receives one schema:

| Reddit/PRAW value | Canonical field | Handling |
|---|---|---|
| `submission.id` | Post `reddit_id` | Bare Reddit base36 ID; SQLite primary key and deduplication key |
| `comment.id` | Comment `reddit_id` | Bare Reddit base36 ID; SQLite primary key and deduplication key |
| `submission.created_utc` | Post `created_utc` | Converted from Unix seconds to timezone-aware ISO 8601 UTC |
| `comment.created_utc` | Comment `created_utc` | Converted the same way |
| `submission.score` / `comment.score` | `score` | Integer snapshot at collection time; scores can later change on Reddit |
| `submission.num_comments` | Post `comment_count` | Reddit's total displayed comment count, not the number sampled locally |
| `submission.permalink` / `comment.permalink` | `permalink` | Stored as an absolute `https://www.reddit.com/...` URL |
| Listing observation | Post `views` | Deduplicated list such as `top:year`, `new`, or both |
| Title/self-text/comment body | Text fields | Preserved for analysis; deleted/removed or short comments are excluded during collection |

No author, username, profile, posting-history, or private-content field exists in the normalized contract.

## Data layers

1. **Collection run** — one authorized execution with status and timestamps.
2. **View run** — one subreddit/sort/time-filter request with `limit_requested`, `posts_returned`, `listing_cap_hit`, and `fetched_at_utc`. Here `listing_cap_hit` means the request returned all requested slots, so additional eligible posts may exist; it does not claim that Reddit's global historical listing boundary was reached.
3. **Canonical content** — deduplicated posts and comments keyed by Reddit ID.
4. **Observations** — view membership, listing position, observed score/counts, comment selection method, and contrarian-candidate status.
5. **Evidence items** — analytical units derived from a combined post title/body or a comment body.
6. **Pattern matches** — occurrence-level candidate matches with triggering signals, stances, roles, work context, and source metadata. Synthetic runs are exported to structured JSON and an audit CSV.
7. **Dossiers and synthesis** — generated Markdown artifacts with passage counts, deduplicated thread counts, anonymized language, unmatched-evidence review, and caveats.

## Analysis dimensions

The analysis engine classifies each evidence item independently across several dimensions:

- **Problem/tactic theme:** the substantive marketing topic.
- **Stance:** frustration, question, no-longer-working claim, emerging tactic, concern, excitement, result, or dissent.
- **Problem–frustration–solution role:** whether the passage describes a problem, expresses frustration, asks about it, proposes or attempts a solution, reports success or failure, or warns about a solution's tradeoffs.
- **Evidence type:** problem statement, question, workaround, outcome, tool evaluation, prediction, or objection.
- **Channel:** paid, SEO/search, social/community, content/brand, email/lifecycle, web/conversion/commerce, AI/automation, cross-channel, or organizational.
- **Work context:** agency, in-house, small-business owner, entrepreneur/founder, beginner/student, or unknown.

Work context may be assigned only when the text explicitly self-identifies the context. It must not be inferred from usernames, profiles, posting history, or demographic clues.

The problem–frustration–solution role is multi-label. For example, one passage may describe a problem, express frustration, and report an unsuccessful attempted solution. A tactic is not counted as a solution merely because it is mentioned; the text must connect it to the problem as a recommendation, attempt, or outcome.

## Dossier output contract

Each subreddit dossier contains:

1. Pull metadata and coverage by view.
2. Ranked recurring problems with occurrence and unique-source counts.
3. For every topic category: problems, associated frustrations, questions, proposed solutions, attempted solutions, reported successes, reported failures, and solution tradeoffs.
4. No-longer-working claims, emerging tactics, and reported outcomes.
5. Channel-specific sections.
6. AI-related disruption.
7. Tools practitioners praise or criticize.
8. Agency/client and organizational friction.
9. Contrarian viewpoints.
10. An anonymized quote bank using short excerpts or paraphrased language.
11. Unmatched high-score evidence for heuristic-gap review.
12. Methodology caveats.

## Synthesis output contract

The cross-subreddit layer produces the ten requested outputs, including ranked problems, audience-context differences, curriculum implications, 2026 change claims, textbook gaps, quantitative counts, and dissent. Arithmetic tables are generated from structured records before narrative synthesis.

The current implementation is deliberately heuristic. Synthetic fixtures are used to find missed language and overly broad signals. Before real reports are relied upon, high-impact matches, excerpts, contrarian classifications, and unmatched high-score passages require manual review; “What changed in 2026” must be presented as practitioner-reported change unless supported by a valid comparison corpus.

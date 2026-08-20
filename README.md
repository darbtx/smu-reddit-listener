# smu-reddit-listener

`smu-reddit-listener` is a read-only, non-commercial instructional market-listening tool for Fall 2026 digital marketing course preparation. It is designed to identify aggregate marketing problems, frustrations, questions, tactics, and changes in public Reddit discussions.

This is not a formal academic-research or human-subjects-research system, and it is not intended to produce publishable academic findings. It is an independent course-preparation project, not an official Reddit product or an official SMU service.

The collector uses Reddit's official authenticated Data API through PRAW. It does **not** collect usernames, profiles, posting histories, private content, or information intended to identify people. It cannot collect anything until Reddit access is authorized, credentials are supplied locally, and its preflight checks pass.

## Public-repository safety

- No Reddit data, generated dossiers, local databases, CSV exports, logs, or credentials are included in the repository.
- `.env`, alternate `.env` files, `praw.ini`, common key files, databases, outputs, exports, and logs are excluded by `.gitignore`.
- `.env.example` contains placeholders only. Real credentials belong in the ignored `.env` file and must never be committed, pasted into issues, or included in screenshots.
- The small corpus in `tests/fixtures/synthetic_corpus.json` is entirely invented and exists only for offline tests.
- Generated synthetic reports are reproducible and intentionally excluded from version control.

The starting subreddits are `r/marketing`, `r/DigitalMarketing`, `r/SEO`, `r/PPC`, `r/socialmedia`, `r/advertising`, `r/smallbusiness`, and `r/Entrepreneur`.

## Collection plan

Each of the eight subreddits has two configured views:

- `top/year`, up to 200 posts
- `new`, up to 200 posts

For each post, the plan selects up to 15 top substantive comments and up to 5 controversial-sort candidates, deduplicated to a maximum of 20. The second sample keeps dissent from disappearing behind consensus sorting; controversial sorting marks only a candidate, not a confirmed contrarian viewpoint.

View observations are stored separately from canonical posts and comments. A post can therefore appear in both views without being duplicated or losing its listing context.

## What it stores

- Posts: Reddit ID, title, body, UTC date, score, comment count, subreddit, permalink, and collection time.
- Comments: Reddit ID, parent post ID, body, UTC date, score, subreddit, permalink, and collection time.
- Up to 20 substantive comments per post that contain at least 40 characters and are not deleted or removed.
- No usernames or profile data.

Reddit IDs are primary keys in SQLite, so running the collector again updates existing records instead of creating duplicates.

## One-time setup

1. Install Python 3.10 or newer.
2. Open Terminal and move into this project folder.
3. Create a private Python environment:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

4. Install the required packages:

   ```bash
   python -m pip install -r requirements.txt
   ```

5. Copy the credential template:

   ```bash
   cp .env.example .env
   ```

6. Complete the Reddit approval process described below. Do not seek or enter legacy OAuth keys unless Reddit explicitly authorizes this project to use the Data API. Never share or commit `.env`.

## Create the empty database (safe; no Reddit call)

```bash
python -m reddit_research.cli init-db
```

The database is stored at `data/reddit_research.sqlite3` by default.

## Inspect the plan safely

This command makes no Reddit request and needs no credentials:

```bash
python -m reddit_research.cli show-plan
```

The architecture and downstream output contracts are documented in `ARCHITECTURE.md`. The pattern vocabulary is in `reddit_research/taxonomy.py`. Synthetic, invented development data is in `tests/fixtures/synthetic_corpus.json`.

## Run the complete pipeline with invented data

This command is offline. It does not load Reddit credentials, import the Reddit client, or make a Reddit request:

```bash
python -m reddit_research.cli analyze-fixture
```

It generates eight synthetic evidence dossiers, a cross-subreddit synthesis, a ranked-problems CSV, an evidence-match audit CSV, and structured JSON under `outputs/synthetic_analysis/`. That directory is ignored by Git. Every generated report is prominently marked as synthetic and must not be interpreted as a finding about Reddit or the 2026 market.

## Collect data (currently paused)

Do not run this command unless Reddit has explicitly approved this instructional project for Data API access and supplied or authorized OAuth credentials. Set `REDDIT_API_APPROVAL_CONFIRMED=true` only after that approval.

First run preflight by itself. This makes minimal authenticated metadata requests, but does not retrieve post or comment listings:

```bash
python -m reddit_research.cli preflight
```

For the first approved live test, use five posts in each of the 16 views and at most five substantive comments per post:

```bash
python -m reddit_research.cli collect --profile live-test
```

After reviewing that test, the full configured run is up to 200 posts in each view and 20 substantive comments per post:

```bash
python -m reddit_research.cli collect --profile production
```

Both collection commands repeat preflight in the same process. Database initialization and collection cannot begin unless every preflight check passes.

PRAW follows Reddit's published API limits. The collector also waits and retries temporary API, network, and server errors, and writes operational logs to `logs/collector.log`. Secrets are never deliberately printed or logged.

## Export clean CSV files without collecting anything new

```bash
python -m reddit_research.cli export
```

This creates `exports/posts.csv` and `exports/comments.csv`.

## Reddit approval and credentials

This use case is being submitted as a limited, non-commercial developer Data API request for instructional course preparation. If Reddit gives the project explicit written permission to use the Data API with OAuth:

1. Follow the credential-registration instructions Reddit supplies with that approval.
2. Copy `.env.example` to `.env`.
3. Enter the authorized client ID, client secret, and a unique user agent in `.env`.
4. Change `REDDIT_API_APPROVAL_CONFIRMED=false` to `true`.
5. Save the file. Do not paste its contents into chat or screenshots.

The collector is read-only and does not request a Reddit username or password.

Required `.env` fields are `REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET`, `REDDIT_USER_AGENT`, and the approval gate `REDDIT_API_APPROVAL_CONFIRMED=true`. Application-only read-only OAuth does not require a Reddit password, refresh token, or end-user login. If Reddit authorizes a different application type or authentication flow, follow Reddit's approval instructions instead of guessing values.

## Handling notes

- Store only what is necessary for course preparation.
- Use anonymized short excerpts or paraphrases in teaching materials.
- Reddit content may be edited or deleted after collection.
- Before live use, the project must add deletion reconciliation so locally stored content removed from Reddit is also removed here.

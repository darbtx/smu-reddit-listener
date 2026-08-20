PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS posts (
    reddit_id TEXT PRIMARY KEY,
    subreddit TEXT NOT NULL,
    title TEXT NOT NULL,
    body TEXT NOT NULL DEFAULT '',
    created_utc TEXT NOT NULL,
    score INTEGER NOT NULL,
    comment_count INTEGER NOT NULL,
    permalink TEXT NOT NULL,
    collected_at_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS comments (
    reddit_id TEXT PRIMARY KEY,
    post_reddit_id TEXT NOT NULL,
    subreddit TEXT NOT NULL,
    body TEXT NOT NULL,
    created_utc TEXT NOT NULL,
    score INTEGER NOT NULL,
    permalink TEXT NOT NULL,
    collected_at_utc TEXT NOT NULL,
    FOREIGN KEY (post_reddit_id) REFERENCES posts(reddit_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_posts_subreddit_created
    ON posts (subreddit, created_utc);

CREATE INDEX IF NOT EXISTS idx_comments_post
    ON comments (post_reddit_id);

CREATE TABLE IF NOT EXISTS collection_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at_utc TEXT NOT NULL,
    finished_at_utc TEXT,
    status TEXT NOT NULL,
    plan_name TEXT NOT NULL,
    error_message TEXT
);

CREATE TABLE IF NOT EXISTS collection_view_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    collection_run_id INTEGER NOT NULL,
    subreddit TEXT NOT NULL,
    sort_method TEXT NOT NULL,
    time_filter TEXT,
    limit_requested INTEGER NOT NULL,
    comment_limit_requested INTEGER NOT NULL,
    posts_returned INTEGER,
    listing_cap_hit INTEGER NOT NULL DEFAULT 0 CHECK (listing_cap_hit IN (0, 1)),
    fetched_at_utc TEXT,
    finished_at_utc TEXT,
    status TEXT NOT NULL,
    error_message TEXT,
    FOREIGN KEY (collection_run_id) REFERENCES collection_runs(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_view_runs_lookup
    ON collection_view_runs (subreddit, sort_method, time_filter, fetched_at_utc);

CREATE TABLE IF NOT EXISTS post_observations (
    collection_view_run_id INTEGER NOT NULL,
    post_reddit_id TEXT NOT NULL,
    listing_position INTEGER NOT NULL,
    observed_score INTEGER NOT NULL,
    observed_comment_count INTEGER NOT NULL,
    PRIMARY KEY (collection_view_run_id, post_reddit_id),
    FOREIGN KEY (collection_view_run_id) REFERENCES collection_view_runs(id) ON DELETE CASCADE,
    FOREIGN KEY (post_reddit_id) REFERENCES posts(reddit_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS comment_observations (
    collection_view_run_id INTEGER NOT NULL,
    comment_reddit_id TEXT NOT NULL,
    post_reddit_id TEXT NOT NULL,
    selection_method TEXT NOT NULL CHECK (selection_method IN ('top', 'controversial')),
    selection_rank INTEGER NOT NULL,
    contrarian_candidate INTEGER NOT NULL DEFAULT 0 CHECK (contrarian_candidate IN (0, 1)),
    observed_score INTEGER NOT NULL,
    PRIMARY KEY (collection_view_run_id, comment_reddit_id),
    FOREIGN KEY (collection_view_run_id) REFERENCES collection_view_runs(id) ON DELETE CASCADE,
    FOREIGN KEY (comment_reddit_id) REFERENCES comments(reddit_id) ON DELETE CASCADE,
    FOREIGN KEY (post_reddit_id) REFERENCES posts(reddit_id) ON DELETE CASCADE
);

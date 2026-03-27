"""
Persistent memory for MaxHeadInjury.
- Logs every tweet with the prompt that generated it
- Tracks engagement metrics (likes, retweets) when available
- Weights prompts by performance so the best topics get used more
"""

import sqlite3
import os
import random
import logging
from datetime import datetime, timezone

log = logging.getLogger(__name__)

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "memory.db")


def _conn() -> sqlite3.Connection:
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with _conn() as con:
        con.executescript("""
            CREATE TABLE IF NOT EXISTS tweets (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                tweet_id    TEXT UNIQUE,
                prompt      TEXT,
                text        TEXT NOT NULL,
                posted_at   TEXT NOT NULL,
                likes       INTEGER DEFAULT 0,
                retweets    INTEGER DEFAULT 0,
                replies     INTEGER DEFAULT 0,
                score       REAL DEFAULT 0.0,
                metrics_updated_at TEXT
            );

            CREATE TABLE IF NOT EXISTS prompt_weights (
                prompt      TEXT PRIMARY KEY,
                uses        INTEGER DEFAULT 0,
                total_score REAL DEFAULT 0.0,
                avg_score   REAL DEFAULT 0.0
            );
        """)


def log_tweet(tweet_id: str | None, prompt: str, text: str):
    """Record a posted tweet."""
    now = datetime.now(timezone.utc).isoformat()
    with _conn() as con:
        con.execute(
            "INSERT OR IGNORE INTO tweets (tweet_id, prompt, text, posted_at) VALUES (?,?,?,?)",
            (tweet_id, prompt, text, now),
        )
        con.execute(
            """INSERT INTO prompt_weights (prompt, uses) VALUES (?, 1)
               ON CONFLICT(prompt) DO UPDATE SET uses = uses + 1""",
            (prompt,),
        )
    log.info(f"Logged tweet to memory DB (prompt: {prompt[:50]}...)")


def get_recent_tweets(n: int = 20) -> list[str]:
    """Return the text of the N most recent tweets to avoid repetition."""
    with _conn() as con:
        rows = con.execute(
            "SELECT text FROM tweets ORDER BY posted_at DESC LIMIT ?", (n,)
        ).fetchall()
    return [r["text"] for r in rows]


def update_metrics(tweet_id: str, likes: int, retweets: int, replies: int):
    """Update engagement metrics for a tweet and recalculate prompt weights."""
    score = likes + (retweets * 3) + (replies * 2)
    now = datetime.now(timezone.utc).isoformat()

    with _conn() as con:
        con.execute(
            """UPDATE tweets
               SET likes=?, retweets=?, replies=?, score=?, metrics_updated_at=?
               WHERE tweet_id=?""",
            (likes, retweets, replies, score, now, tweet_id),
        )
        # Recalculate avg_score for this prompt
        row = con.execute(
            "SELECT prompt FROM tweets WHERE tweet_id=?", (tweet_id,)
        ).fetchone()
        if row:
            prompt = row["prompt"]
            con.execute(
                """UPDATE prompt_weights
                   SET total_score = (SELECT COALESCE(SUM(score),0) FROM tweets WHERE prompt=?),
                       avg_score   = (SELECT COALESCE(AVG(score),0) FROM tweets WHERE prompt=?)
                   WHERE prompt=?""",
                (prompt, prompt, prompt),
            )


def weighted_prompt_choice(all_prompts: list[str]) -> str:
    """
    Pick a prompt, weighted by avg engagement score.
    New/untried prompts get a neutral weight so they still get used.
    """
    with _conn() as con:
        rows = con.execute(
            "SELECT prompt, avg_score FROM prompt_weights"
        ).fetchall()
    known = {r["prompt"]: max(r["avg_score"], 0.1) for r in rows}

    weights = []
    for p in all_prompts:
        weights.append(known.get(p, 1.0))  # unseen prompts get weight 1.0

    # Cap max weight at 3x the min to prevent a few prompts dominating
    min_w = min(weights)
    weights = [min(w, min_w * 3) for w in weights]

    return random.choices(all_prompts, weights=weights, k=1)[0]


def get_stats() -> list[dict]:
    """Return prompt performance stats for inspection."""
    with _conn() as con:
        rows = con.execute(
            "SELECT prompt, uses, avg_score FROM prompt_weights ORDER BY avg_score DESC"
        ).fetchall()
    return [dict(r) for r in rows]

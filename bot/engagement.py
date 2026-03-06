"""
Engagement logic: reply to mentions, search & dunk on SEC tweets.
"""

import logging
import random
from bot import twitter_client as tc
from bot import tweet_generator as tg
from bot.persona import ENGAGEMENT_TARGETS
from bot.memory import update_metrics, _conn

log = logging.getLogger(__name__)

# In-memory sets to avoid double-replying in a single session
_replied_tweet_ids: set[str] = set()


def _get_username_map(response) -> dict[str, str]:
    """Build a map of author_id -> username from a Tweepy response."""
    if not response or not hasattr(response, "includes") or not response.includes:
        return {}
    users = response.includes.get("users", [])
    return {str(u.id): u.username for u in users}


def handle_mentions(client, bot_user_id: str, since_id: str | None, dry_run: bool) -> str | None:
    """Reply to any new mentions. Returns the newest mention ID seen."""
    response = tc.get_mentions(client, bot_user_id, since_id)
    if not response or not response.data:
        log.info("No new mentions.")
        return since_id

    username_map = _get_username_map(response)
    newest_id = since_id

    for tweet in response.data:
        tweet_id = str(tweet.id)
        if tweet_id in _replied_tweet_ids:
            continue

        author_handle = username_map.get(str(tweet.author_id), "someone")
        reply_text = tg.generate_reply(tweet.text, author_handle)

        tc.reply_to_tweet(client, reply_text, tweet_id, dry_run=dry_run)
        _replied_tweet_ids.add(tweet_id)

        if newest_id is None or int(tweet_id) > int(newest_id):
            newest_id = tweet_id

    return newest_id


def refresh_tweet_metrics(client) -> None:
    """
    Pull engagement metrics for recent tweets and update the DB.
    Requires paid X API tier — silently skips if access is denied.
    This is what teaches the bot which topics land best.
    """
    with _conn() as con:
        rows = con.execute(
            "SELECT tweet_id FROM tweets WHERE tweet_id IS NOT NULL ORDER BY posted_at DESC LIMIT 50"
        ).fetchall()

    tweet_ids = [r["tweet_id"] for r in rows if r["tweet_id"] != "dry_run_id"]
    if not tweet_ids:
        return

    try:
        response = client.get_tweets(
            ids=tweet_ids,
            tweet_fields=["public_metrics"],
        )
        if not response or not response.data:
            return
        for tweet in response.data:
            m = tweet.public_metrics or {}
            update_metrics(
                str(tweet.id),
                likes=m.get("like_count", 0),
                retweets=m.get("retweet_count", 0),
                replies=m.get("reply_count", 0),
            )
        log.info(f"Refreshed metrics for {len(response.data)} tweets")
    except Exception as e:
        log.debug(f"Metrics refresh skipped (likely free tier): {e}")


def engage_with_sec_tweets(client, dry_run: bool, replies_per_run: int = 3) -> None:
    """Search for popular SEC tweets and reply with hot takes."""
    # Pick random targets so we cycle through topics
    targets = random.sample(ENGAGEMENT_TARGETS, min(3, len(ENGAGEMENT_TARGETS)))
    replied_this_run = 0

    for query in targets:
        if replied_this_run >= replies_per_run:
            break

        response = tc.search_recent_tweets(client, query, max_results=10)
        if not response or not response.data:
            continue

        username_map = _get_username_map(response)

        # Sort by engagement (likes + retweets) descending so we reply to popular tweets
        tweets = sorted(
            response.data,
            key=lambda t: (
                (t.public_metrics.get("like_count", 0) + t.public_metrics.get("retweet_count", 0))
                if t.public_metrics else 0
            ),
            reverse=True,
        )

        for tweet in tweets:
            tweet_id = str(tweet.id)
            if tweet_id in _replied_tweet_ids:
                continue

            author_handle = username_map.get(str(tweet.author_id), "someone")
            reply_text = tg.generate_engagement_tweet(tweet.text, author_handle)

            tc.reply_to_tweet(client, reply_text, tweet_id, dry_run=dry_run)
            _replied_tweet_ids.add(tweet_id)
            replied_this_run += 1

            if replied_this_run >= replies_per_run:
                break

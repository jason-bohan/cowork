"""
Tweepy wrapper for all Twitter API interactions.
"""

import os
import tweepy
import logging

log = logging.getLogger(__name__)


def get_client() -> tweepy.Client:
    return tweepy.Client(
        bearer_token=os.environ["TWITTER_BEARER_TOKEN"],
        consumer_key=os.environ["TWITTER_API_KEY"],
        consumer_secret=os.environ["TWITTER_API_SECRET"],
        access_token=os.environ["TWITTER_ACCESS_TOKEN"],
        access_token_secret=os.environ["TWITTER_ACCESS_SECRET"],
        wait_on_rate_limit=True,
    )


def post_tweet(client: tweepy.Client, text: str, dry_run: bool = False) -> str | None:
    """Post an original tweet. Returns tweet ID or None on failure."""
    if dry_run:
        log.info(f"[DRY RUN] Would post: {text}")
        return "dry_run_id"
    try:
        response = client.create_tweet(text=text)
        tweet_id = response.data["id"]
        log.info(f"Posted tweet {tweet_id}: {text[:60]}...")
        return tweet_id
    except tweepy.TweepyException as e:
        log.error(f"Failed to post tweet: {e}")
        return None


def reply_to_tweet(
    client: tweepy.Client,
    text: str,
    reply_to_id: str,
    dry_run: bool = False,
) -> str | None:
    """Reply to a tweet. Returns reply tweet ID or None on failure."""
    if dry_run:
        log.info(f"[DRY RUN] Would reply to {reply_to_id}: {text}")
        return "dry_run_id"
    try:
        response = client.create_tweet(
            text=text,
            in_reply_to_tweet_id=reply_to_id,
        )
        tweet_id = response.data["id"]
        log.info(f"Replied {tweet_id} to {reply_to_id}: {text[:60]}...")
        return tweet_id
    except tweepy.TweepyException as e:
        log.error(f"Failed to reply to {reply_to_id}: {e}")
        return None


def get_mentions(client: tweepy.Client, bot_user_id: str, since_id: str | None = None):
    """Fetch recent mentions of the bot."""
    try:
        kwargs = dict(
            id=bot_user_id,
            tweet_fields=["author_id", "text"],
            expansions=["author_id"],
            user_fields=["username"],
            max_results=10,
        )
        if since_id:
            kwargs["since_id"] = since_id
        return client.get_users_mentions(**kwargs)
    except tweepy.TweepyException as e:
        log.error(f"Failed to fetch mentions: {e}")
        return None


def search_recent_tweets(client: tweepy.Client, query: str, max_results: int = 10):
    """Search recent tweets by query string."""
    try:
        return client.search_recent_tweets(
            query=f"{query} -is:retweet lang:en",
            tweet_fields=["author_id", "text", "public_metrics"],
            expansions=["author_id"],
            user_fields=["username"],
            max_results=max_results,
        )
    except tweepy.TweepyException as e:
        log.error(f"Search failed for '{query}': {e}")
        return None


def get_my_user_id(client: tweepy.Client) -> str | None:
    """Get the authenticated user's ID."""
    try:
        me = client.get_me()
        return me.data.id
    except tweepy.TweepyException as e:
        log.error(f"Failed to get user ID: {e}")
        return None

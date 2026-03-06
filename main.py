"""
MaxHeadInjury Twitter Bot
Entry point. Schedules original tweets, mention replies, and SEC engagement.
"""

import os
import logging
import sys
from dotenv import load_dotenv
from apscheduler.schedulers.blocking import BlockingScheduler

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
log = logging.getLogger("MaxHeadInjury")

from bot import twitter_client as tc
from bot import tweet_generator as tg
from bot.engagement import handle_mentions, engage_with_sec_tweets, refresh_tweet_metrics
from bot.memory import init_db, log_tweet

DRY_RUN = os.getenv("DRY_RUN", "false").lower() == "true"
POST_ONLY = os.getenv("POST_ONLY", "false").lower() == "true"
POST_INTERVAL = int(os.getenv("POST_INTERVAL_MINUTES", "180"))
ENGAGE_INTERVAL = int(os.getenv("ENGAGE_INTERVAL_MINUTES", "30"))

client = tc.get_client()
bot_user_id: str | None = None
last_mention_id: str | None = None


def job_post_original():
    log.info("--- Generating original tweet ---")
    tweet, prompt = tg.generate_original_tweet()
    log.info(f"Tweet: {tweet}")
    tweet_id = tc.post_tweet(client, tweet, dry_run=DRY_RUN)
    log_tweet(tweet_id, prompt, tweet)


def job_handle_mentions():
    global last_mention_id
    if not bot_user_id:
        return
    log.info("--- Checking mentions ---")
    last_mention_id = handle_mentions(client, bot_user_id, last_mention_id, dry_run=DRY_RUN)


def job_engage_sec():
    log.info("--- Engaging with SEC tweets ---")
    engage_with_sec_tweets(client, dry_run=DRY_RUN)


def main():
    global bot_user_id

    init_db()
    log.info("MaxHeadInjury bot starting up...")
    if DRY_RUN:
        log.info("*** DRY RUN MODE — no tweets will actually be posted ***")

    bot_user_id = tc.get_my_user_id(client)
    if bot_user_id:
        log.info(f"Authenticated as user ID {bot_user_id}")
    else:
        log.warning("Could not get user ID — mention replies disabled")

    if POST_ONLY:
        log.info("POST_ONLY mode — mentions and SEC engagement disabled (free tier)")

    # Fire once immediately on startup
    job_post_original()
    if not POST_ONLY:
        job_handle_mentions()
        job_engage_sec()

    scheduler = BlockingScheduler(timezone="America/New_York")

    scheduler.add_job(job_post_original, "interval", minutes=POST_INTERVAL, id="original_tweet")
    # Metrics refresh runs always — silently no-ops on free tier
    scheduler.add_job(lambda: refresh_tweet_metrics(client), "interval", hours=6, id="metrics_refresh")
    if not POST_ONLY:
        scheduler.add_job(job_handle_mentions, "interval", minutes=15, id="mentions")
        scheduler.add_job(job_engage_sec, "interval", minutes=ENGAGE_INTERVAL, id="sec_engagement")

    log.info(
        f"Scheduler running — original tweets every {POST_INTERVAL}min"
        + ("" if POST_ONLY else f", mentions every 15min, SEC engagement every {ENGAGE_INTERVAL}min")
    )
    scheduler.start()


if __name__ == "__main__":
    main()

"""
Uses Claude to generate tweets in MaxHeadInjury's voice.
Integrates with memory.py to avoid repetition and learn from engagement.
"""

import time
import logging
import anthropic
from bot.persona import SYSTEM_PROMPT, ORIGINAL_TWEET_PROMPTS, REPLY_SYSTEM_ADDENDUM
from bot.memory import weighted_prompt_choice, get_recent_tweets

logger = logging.getLogger(__name__)


def _call_claude(system: str, user_prompt: str) -> str:
    client = anthropic.Anthropic()
    for attempt in range(4):
        try:
            message = client.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=120,
                messages=[{"role": "user", "content": user_prompt}],
                system=system,
            )
            tweet = message.content[0].text.strip()
            # Strip quotes if Claude wrapped it in them
            if tweet.startswith('"') and tweet.endswith('"'):
                tweet = tweet[1:-1].strip()
            return tweet[:280]
        except anthropic.OverloadedError:
            if attempt < 3:
                wait = 30 * (2 ** attempt)
                logger.warning(f"Claude overloaded, retrying in {wait}s (attempt {attempt + 1}/4)")
                time.sleep(wait)
            else:
                raise
        except anthropic.APIStatusError as e:
            if e.status_code == 529 and attempt < 3:
                wait = 30 * (2 ** attempt)
                logger.warning(f"Claude overloaded (529), retrying in {wait}s (attempt {attempt + 1}/4)")
                time.sleep(wait)
            else:
                raise


def generate_original_tweet() -> tuple[str, str]:
    """
    Generate a fresh original tweet.
    Returns (tweet_text, prompt_used) so the caller can log it.
    Picks prompts weighted by past engagement, and passes recent tweets
    to Claude so it avoids repeating itself.
    """
    prompt = weighted_prompt_choice(ORIGINAL_TWEET_PROMPTS)

    recent = get_recent_tweets(30)
    avoid_block = ""
    if recent:
        recent_str = "\n".join(f"- {t}" for t in recent)
        avoid_block = (
            f"\n\nRECENT TWEETS (do NOT repeat these ideas, angles, or phrasings — "
            f"find a completely different observation):\n{recent_str}"
        )

    system = SYSTEM_PROMPT + avoid_block
    tweet = _call_claude(system, prompt)
    return tweet, prompt


def generate_reply(original_tweet_text: str, author_handle: str) -> str:
    """Generate a reply to someone's tweet."""
    system = SYSTEM_PROMPT + "\n\n" + REPLY_SYSTEM_ADDENDUM
    prompt = f"Reply to this tweet from @{author_handle}:\n\n\"{original_tweet_text}\""
    return _call_claude(system, prompt)


def generate_engagement_tweet(target_tweet_text: str, author_handle: str) -> str:
    """Generate a reply to an SEC-related tweet found during engagement sweep."""
    system = SYSTEM_PROMPT + "\n\n" + REPLY_SYSTEM_ADDENDUM
    prompt = (
        f"This SEC fan @{author_handle} posted:\n\n\"{target_tweet_text}\"\n\n"
        "Reply to this. Be funny and on-brand. Dunk on the conference, not the person."
    )
    return _call_claude(system, prompt)

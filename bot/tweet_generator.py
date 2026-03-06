"""
Uses Claude to generate tweets in MaxHeadInjury's voice.
"""

import random
import anthropic
from bot.persona import SYSTEM_PROMPT, ORIGINAL_TWEET_PROMPTS, REPLY_SYSTEM_ADDENDUM


def _call_claude(system: str, user_prompt: str) -> str:
    client = anthropic.Anthropic()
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


def generate_original_tweet() -> str:
    """Generate a fresh original tweet."""
    prompt = random.choice(ORIGINAL_TWEET_PROMPTS)
    return _call_claude(SYSTEM_PROMPT, prompt)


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

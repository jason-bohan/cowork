# MaxHeadInjury Twitter Bot

A Twitter/X bot powered by Claude AI. VT Hokies fan. ACC loyalist. Philosopher of SEC mediocrity.
Humor style: Mitch Hedberg meets George Carlin meets someone who watched too much VT football.

## Setup

### 1. Twitter Developer Account
1. Go to developer.twitter.com and create an app
2. Under your app → Settings → User authentication settings
   - Enable **Read and Write** permissions
   - App type: **Web App** (required for OAuth 1.0a user tokens)
3. Generate **API Key & Secret** and **Access Token & Secret**
4. Copy your **Bearer Token**

### 2. Anthropic API Key
Get one at console.anthropic.com

### 3. Configure
```bash
cp .env.example .env
# Fill in all credentials in .env
```

### 4. Install & run
```bash
pip install -r requirements.txt

# Test with dry run first (prints tweets, doesn't post)
DRY_RUN=true python main.py

# Go live
python main.py
```

## What it does

| Job | Frequency | Description |
|-----|-----------|-------------|
| Original tweet | Every 3 hours | VT love, ACC love, SEC carnage |
| Mentions | Every 15 min | Replies to @MaxHeadInjury mentions |
| SEC engagement | Every 30 min | Hunts popular SEC tweets and dunks |

## File structure

```
cowork/
├── main.py                 # Entry point & scheduler
├── requirements.txt
├── .env                    # Your credentials (never commit this)
├── .env.example
└── bot/
    ├── persona.py          # Personality, prompts, engagement targets
    ├── tweet_generator.py  # Claude API calls
    ├── twitter_client.py   # Tweepy wrapper
    └── engagement.py       # Mention handling & SEC dunking logic
```

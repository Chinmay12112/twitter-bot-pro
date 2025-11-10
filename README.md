# Twitter Bot

A production-ready Twitter (X) automation bot written in Python.

## Features

- Daily quote posting at 9:00 AM IST with auto hashtags and generated image.
- Intelligent auto-replies to mentions and DMs using OpenAI.
- Hashtag monitoring to find and engage with potential clients.
- Sentiment analysis and adaptive responses.
- Analytics with daily CSV reports and optional lightweight dashboard.

## Tech Stack

- Python 3.10+
- tweepy (Twitter API v2)
- OpenAI (GPT-4o family)
- APScheduler (cron & intervals)
- SQLite (built-in)
- NLTK VADER for sentiment
- Pillow for image generation
- Flask (optional dashboard)

## Setup

1. Clone or create this directory.
2. Create and activate a virtual environment.
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Copy `.env.example` to `.env` and fill in your keys.
5. Run first-time NLTK data fetch (the app will auto-download VADER if missing).
6. Start the bot:
   ```bash
   python -m twitter_bot.main
   ```

## Configuration

See `config.py` for:
- Post time (IST)
- Hashtags to monitor
- Keywords for replies
- Rate limits
- Sentiment thresholds

## Database

SQLite database at `data/bot.db`. Schema auto-initialized on first run.

## Notes

- Ensure your Twitter developer account has appropriate access for posting, searching, and (optionally) DMs.
- Never commit your `.env`.

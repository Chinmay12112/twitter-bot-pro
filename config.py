import os
from datetime import timedelta

POST_TIME = os.getenv("POST_TIME", "09:00")  # IST
TIMEZONE = os.getenv("TIMEZONE", "Asia/Kolkata")

HASHTAGS_TO_MONITOR = os.getenv("HASHTAGS_TO_MONITOR", "freelancing,webdevelopment,AItools").split(",")
REPLY_KEYWORDS = os.getenv("REPLY_KEYWORDS", "pricing,cost,hire,available").split(",")
MAX_REPLIES_PER_HOUR = int(os.getenv("MAX_REPLIES_PER_HOUR", "30"))
SENTIMENT_ALERT_THRESHOLD = float(os.getenv("SENTIMENT_ALERT_THRESHOLD", "-0.5"))

INTERACTION_WINDOW = timedelta(hours=1)
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
DB_PATH = os.path.join(DATA_DIR, "bot.db")
QUOTES_PATH = os.path.join(DATA_DIR, "quotes.json")
LOG_DIR = os.path.join(os.path.dirname(__file__), "logs")

OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

# Interaction caps
MAX_INTERACTIONS_PER_HOUR = int(os.getenv("MAX_INTERACTIONS_PER_HOUR", str(MAX_REPLIES_PER_HOUR)))

# Hashtags per category for quotes
QUOTE_HASHTAGS = {
    "Business": ["#business", "#entrepreneur", "#startup"],
    "Success": ["#success", "#goals", "#mindset"],
    "Motivation": ["#motivation", "#inspiration", "#positivity"],
    "Technology": ["#technology", "#AI", "#coding"],
}

import logging
from datetime import datetime, timedelta

from config import HASHTAGS_TO_MONITOR, MAX_INTERACTIONS_PER_HOUR
from utils.twitter_api import TwitterAPI
from utils.database import log_interaction, get_state, set_state
from bot.sentiment_analyzer import analyze_sentiment
from utils.openai_helper import generate_reply

logger = logging.getLogger(__name__)

KEYWORDS_BOOST = ["hire", "looking for", "need", "build", "pricing", "quote", "project"]
BIO_KEYWORDS = ["founder", "ceo", "cto", "marketing", "product", "startup", "recruiter"]


def _score(tweet) -> int:
    score = 0
    followers = tweet['user'].get('followers', 0)
    if followers >= 5000:
        score += 40
    elif followers >= 1000:
        score += 25
    elif followers >= 200:
        score += 10
    metrics = tweet.get('metrics', {})
    score += min(20, (metrics.get('like_count', 0) + metrics.get('retweet_count', 0)) // 2)
    text = (tweet.get('text') or '').lower()
    for k in KEYWORDS_BOOST:
        if k in text:
            score += 5
    bio = (tweet['user'].get('description') or '').lower()
    for b in BIO_KEYWORDS:
        if b in bio:
            score += 3
    return min(score, 100)


def _within_limit() -> bool:
    key = "interact_count"
    ts_key = "interact_reset_ts"
    now = datetime.utcnow()
    reset = get_state(ts_key)
    count = int(get_state(key) or 0)
    if not reset:
        set_state(ts_key, now.isoformat())
        set_state(key, "0")
        return True
    reset_dt = datetime.fromisoformat(reset)
    if now - reset_dt >= timedelta(hours=1):
        set_state(ts_key, now.isoformat())
        set_state(key, "0")
        return True
    return count < MAX_INTERACTIONS_PER_HOUR


def _inc():
    key = "interact_count"
    set_state(key, str(int(get_state(key) or 0) + 1))


def _query_from_tags(tags):
    parts = [f"#{t}" for t in tags]
    return " OR ".join(parts) + " -is:retweet lang:en"


def monitor_hashtags(hashtags):
    tw = TwitterAPI()
    query = _query_from_tags(hashtags)
    return tw.search_recent(query, max_results=25)


def run_hashtag_monitor():
    if not _within_limit():
        logger.info("Interaction cap reached")
        return
    tweets = monitor_hashtags(HASHTAGS_TO_MONITOR)
    tw = TwitterAPI()
    for t in tweets:
        if not _within_limit():
            break
        score = _score(t)
        if score < 50:
            continue
        try:
            label, sent = analyze_sentiment(t['text'])
            ctx = {
                'mention_text': t['text'],
                'username': t['user'].get('username'),
                'followers': t['user'].get('followers', 0),
                'bio': t['user'].get('description', ''),
                'keywords': KEYWORDS_BOOST,
                'sentiment_label': label,
                'sentiment_score': sent,
            }
            reply = generate_reply(ctx)
            reply = reply[:260]
            tw.like_tweet(t['id'])
            reply_id = tw.reply_to_tweet(t['id'], f"@{t['user']['username']} {reply}")
            if reply_id:
                _inc()
                log_interaction(t['user']['id'], t['user']['username'], t['id'], 'hashtag', reply, sent)
                logger.info("Interacted with tweet %s (score=%s)", t['id'], score)
        except Exception:
            logger.exception("Failed interacting with tweet %s", t.get('id'))

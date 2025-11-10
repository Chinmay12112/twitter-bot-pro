import logging
from datetime import datetime, timedelta
from typing import Optional

from config import REPLY_KEYWORDS, MAX_REPLIES_PER_HOUR
from utils.database import get_state, set_state, log_interaction
from utils.twitter_api import TwitterAPI
from bot.sentiment_analyzer import analyze_sentiment
from utils.openai_helper import generate_reply

logger = logging.getLogger(__name__)


def _is_within_limit() -> bool:
    key = "replies_count"
    ts_key = "replies_reset_ts"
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
    return count < MAX_REPLIES_PER_HOUR


def _inc_reply_count():
    key = "replies_count"
    count = int(get_state(key) or 0) + 1
    set_state(key, str(count))


def _extract_keywords(text: str):
    t = (text or "").lower()
    return [k for k in REPLY_KEYWORDS if k in t]


def handle_mention(m):
    text = m.get('text', '')
    user = m.get('user', {})
    label, score = analyze_sentiment(text)
    ctx = {
        'mention_text': text,
        'username': user.get('username'),
        'followers': user.get('followers', 0),
        'bio': user.get('description', ''),
        'keywords': _extract_keywords(text),
        'sentiment_label': label,
        'sentiment_score': score,
    }
    reply = generate_reply(ctx)
    if len(reply) > 270:
        reply = reply[:270]
    return reply, score


def poll_mentions_and_dms():
    if not _is_within_limit():
        logger.info("Reply rate limit reached for this hour")
        return
    tw = TwitterAPI()
    since_id = get_state('last_mention_id')
    mentions = tw.get_mentions(since_id=since_id, max_results=50)
    last_id = since_id
    for m in mentions:
        last_id = m['id']
        if not _is_within_limit():
            break
        try:
            reply, sent = handle_mention(m)
            reply_id = tw.reply_to_tweet(m['id'], f"@{m['user']['username']} {reply}")
            if reply_id:
                _inc_reply_count()
                log_interaction(m['user']['id'], m['user']['username'], m['id'], 'mention', reply, sent)
                logger.info("Replied to mention %s", m['id'])
        except Exception:
            logger.exception("Failed to handle mention %s", m['id'])
    if last_id and last_id != since_id:
        set_state('last_mention_id', str(last_id))

import csv
import logging
import os
from datetime import date, datetime
import sqlite3

from config import DATA_DIR, DB_PATH, SENTIMENT_ALERT_THRESHOLD
from utils.twitter_api import TwitterAPI
from utils.database import insert_daily_analytics
from utils.notifications import escalate

logger = logging.getLogger(__name__)


def _get_conn():
    return sqlite3.connect(DB_PATH, detect_types=sqlite3.PARSE_DECLTYPES)


def _today_str():
    return date.today().isoformat()


def _get_today_counts():
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM interactions WHERE DATE(created_at)=DATE(?) AND interaction_type='mention'", (date.today(),))
    mentions = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM interactions WHERE DATE(created_at)=DATE(?) AND our_response IS NOT NULL", (date.today(),))
    replies = cur.fetchone()[0]
    cur.execute("SELECT AVG(sentiment) FROM interactions WHERE DATE(created_at)=DATE(?)", (date.today(),))
    avg_sent = cur.fetchone()[0] or 0.0
    cur.execute("SELECT tweet_id FROM tweets WHERE DATE(posted_at)=DATE(?)", (date.today(),))
    tweet_ids = [r[0] for r in cur.fetchall()]
    conn.close()
    return mentions, replies, avg_sent, tweet_ids


def _compute_engagement_rate(followers_count: int, tweet_ids):
    if followers_count <= 0:
        return 0.0
    tw = TwitterAPI()
    total = 0
    for tid in tweet_ids:
        m = tw.get_tweet_metrics(tid)
        total += m.get('like_count', 0) + m.get('retweet_count', 0) + m.get('reply_count', 0)
    return round(total / max(followers_count, 1), 4)


def _export_csv(row):
    reports_dir = os.path.join(DATA_DIR, 'reports')
    os.makedirs(reports_dir, exist_ok=True)
    path = os.path.join(reports_dir, f"daily_{_today_str().replace('-', '')}.csv")
    header = ["date", "followers_count", "mentions_count", "replies_sent", "avg_sentiment", "engagement_rate"]
    write_header = not os.path.exists(path)
    with open(path, 'a', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        if write_header:
            w.writerow(header)
        w.writerow([row['date'], row['followers_count'], row['mentions_count'], row['replies_sent'], row['avg_sentiment'], row['engagement_rate']])
    return path


def generate_daily_report():
    logger.info("Generating daily analytics report")
    tw = TwitterAPI()
    followers = tw.get_my_followers_count()
    mentions, replies, avg_sent, tweet_ids = _get_today_counts()
    engagement = _compute_engagement_rate(followers, tweet_ids)
    row = {
        'date': date.today(),
        'followers_count': followers,
        'mentions_count': mentions,
        'replies_sent': replies,
        'avg_sentiment': round(avg_sent, 4),
        'engagement_rate': engagement,
    }
    insert_daily_analytics(row['date'], followers, mentions, replies, row['avg_sentiment'], engagement)
    csv_path = _export_csv(row)
    logger.info("Daily report saved to %s", csv_path)
    if row['avg_sentiment'] <= SENTIMENT_ALERT_THRESHOLD:
        msg = f"Negative sentiment spike detected: avg={row['avg_sentiment']} on {row['date']}"
        escalate("Sentiment Alert", msg)
        logger.warning(msg)

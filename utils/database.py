import os
import sqlite3
import logging
from datetime import datetime, date
from typing import Optional, Dict, Any, List

from config import DB_PATH, DATA_DIR


def _connect():
    os.makedirs(DATA_DIR, exist_ok=True)
    return sqlite3.connect(DB_PATH, detect_types=sqlite3.PARSE_DECLTYPES)


def init_db():
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tweets (
            id INTEGER PRIMARY KEY,
            tweet_id TEXT UNIQUE,
            content TEXT,
            type TEXT,
            likes INTEGER DEFAULT 0,
            retweets INTEGER DEFAULT 0,
            replies INTEGER DEFAULT 0,
            posted_at TIMESTAMP
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS interactions (
            id INTEGER PRIMARY KEY,
            user_id TEXT,
            username TEXT,
            tweet_id TEXT,
            interaction_type TEXT,
            our_response TEXT,
            sentiment REAL,
            created_at TIMESTAMP
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS analytics (
            id INTEGER PRIMARY KEY,
            date DATE,
            followers_count INTEGER,
            mentions_count INTEGER,
            replies_sent INTEGER,
            avg_sentiment REAL,
            engagement_rate REAL
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS state (
            key TEXT PRIMARY KEY,
            value TEXT
        );
        """
    )
    conn.commit()
    conn.close()


def set_state(key: str, value: str):
    conn = _connect()
    cur = conn.cursor()
    cur.execute("REPLACE INTO state(key, value) VALUES (?, ?)", (key, value))
    conn.commit()
    conn.close()


def get_state(key: str) -> Optional[str]:
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT value FROM state WHERE key=?", (key,))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def log_tweet(tweet_id: str, content: str, ttype: str, posted_at: Optional[datetime] = None):
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "INSERT OR IGNORE INTO tweets(tweet_id, content, type, posted_at) VALUES (?, ?, ?, ?)",
        (tweet_id, content, ttype, posted_at or datetime.utcnow()),
    )
    conn.commit()
    conn.close()


def log_interaction(user_id: str, username: str, tweet_id: str, interaction_type: str, our_response: str, sentiment: Optional[float]):
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO interactions(user_id, username, tweet_id, interaction_type, our_response, sentiment, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (user_id, username, tweet_id, interaction_type, our_response, sentiment, datetime.utcnow()),
    )
    conn.commit()
    conn.close()


def get_today_metrics() -> Dict[str, Any]:
    conn = _connect()
    cur = conn.cursor()
    today = date.today()
    cur.execute("SELECT COUNT(*) FROM interactions WHERE DATE(created_at)=DATE(?)", (today,))
    interactions_cnt = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM tweets WHERE DATE(posted_at)=DATE(?)", (today,))
    tweets_cnt = cur.fetchone()[0]
    cur.execute("SELECT AVG(sentiment) FROM interactions WHERE DATE(created_at)=DATE(?)", (today,))
    avg_sent = cur.fetchone()[0] or 0.0
    conn.close()
    return {
        "interactions": interactions_cnt,
        "tweets": tweets_cnt,
        "avg_sentiment": avg_sent,
    }


def insert_daily_analytics(date_obj: date, followers_count: int, mentions_count: int, replies_sent: int, avg_sentiment: float, engagement_rate: float):
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO analytics(date, followers_count, mentions_count, replies_sent, avg_sentiment, engagement_rate) VALUES (?, ?, ?, ?, ?, ?)",
        (date_obj, followers_count, mentions_count, replies_sent, avg_sentiment, engagement_rate),
    )
    conn.commit()
    conn.close()


def recent_interactions(hours: int = 1) -> List[sqlite3.Row]:
    conn = _connect()
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM interactions WHERE created_at >= datetime('now', ?) ORDER BY created_at DESC",
        (f'-{hours} hours',)
    )
    rows = cur.fetchall()
    conn.close()
    return rows

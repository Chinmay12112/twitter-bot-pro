import logging
import time
from typing import List, Optional, Dict, Any
import tweepy
import os

logger = logging.getLogger(__name__)


class TwitterAPI:
    def __init__(self):
        self.api_key = os.getenv("TWITTER_API_KEY")
        self.api_secret = os.getenv("TWITTER_API_SECRET")
        self.access_token = os.getenv("TWITTER_ACCESS_TOKEN")
        self.access_secret = os.getenv("TWITTER_ACCESS_TOKEN_SECRET")
        self.bearer = os.getenv("TWITTER_BEARER_TOKEN")

        if not all([self.api_key, self.api_secret, self.access_token, self.access_secret, self.bearer]):
            logger.warning("Twitter credentials missing; functionality will be limited.")

        self.client = tweepy.Client(
            bearer_token=self.bearer,
            consumer_key=self.api_key,
            consumer_secret=self.api_secret,
            access_token=self.access_token,
            access_token_secret=self.access_secret,
            wait_on_rate_limit=True,
        )

        auth = tweepy.OAuth1UserHandler(self.api_key, self.api_secret, self.access_token, self.access_secret)
        self.api_v1 = tweepy.API(auth, wait_on_rate_limit=True)

    def _retry(self, func, *args, **kwargs):
        retries = kwargs.pop("retries", 3)
        backoff = 2
        for attempt in range(retries):
            try:
                return func(*args, **kwargs)
            except tweepy.TooManyRequests as e:
                sleep_for = int(getattr(e, 'retry_after', 60))
                logger.warning(f"Rate limited. Sleeping {sleep_for}s")
                time.sleep(sleep_for)
            except Exception as e:
                logger.exception("Twitter API error: %s", e)
                if attempt == retries - 1:
                    raise
                time.sleep(backoff ** attempt)

    def post_tweet(self, text: str, media_path: Optional[str] = None) -> Optional[str]:
        media_id = None
        if media_path:
            try:
                media = self.api_v1.media_upload(media_path)
                media_id = media.media_id_string
            except Exception:
                logger.exception("Failed to upload media; posting without media")
        if media_id:
            res = self._retry(self.client.create_tweet, text=text, media_ids=[media_id])
        else:
            res = self._retry(self.client.create_tweet, text=text)
        if res and res.data:
            return res.data.get('id')
        return None

    def reply_to_tweet(self, in_reply_to_tweet_id: str, text: str) -> Optional[str]:
        res = self._retry(self.client.create_tweet, text=text, in_reply_to_tweet_id=in_reply_to_tweet_id)
        if res and res.data:
            return res.data.get('id')
        return None

    def like_tweet(self, tweet_id: str):
        me = self._retry(self.client.get_me)
        if me and me.data:
            self._retry(self.client.like, me.data.id, tweet_id)

    def retweet(self, tweet_id: str):
        me = self._retry(self.client.get_me)
        if me and me.data:
            self._retry(self.client.retweet, me.data.id, tweet_id)

    def follow_user(self, user_id: str):
        me = self._retry(self.client.get_me)
        if me and me.data:
            self._retry(self.client.follow_user, me.data.id, user_id)

    def search_recent(self, query: str, max_results: int = 20) -> List[Dict[str, Any]]:
        res = self._retry(self.client.search_recent_tweets, query=query, max_results=max_results,
                          tweet_fields=["author_id","created_at","public_metrics","text"],
                          user_fields=["username","name","public_metrics","description"],
                          expansions=["author_id"]) 
        tweets = []
        if not res:
            return tweets
        users = {u.id: u for u in getattr(res, 'includes', {}).get('users', [])}
        for t in res.data or []:
            u = users.get(t.author_id)
            tweets.append({
                "id": t.id,
                "text": t.text,
                "created_at": t.created_at,
                "author_id": t.author_id,
                "user": {
                    "id": u.id if u else None,
                    "username": u.username if u else None,
                    "name": u.name if u else None,
                    "followers": (u.public_metrics or {}).get('followers_count') if u else 0,
                    "description": getattr(u, 'description', '') if u else ''
                },
                "metrics": t.public_metrics or {}
            })
        return tweets

    def get_mentions(self, since_id: Optional[str] = None, max_results: int = 50) -> List[Dict[str, Any]]:
        me = self._retry(self.client.get_me)
        if not me or not me.data:
            return []
        res = self._retry(self.client.get_users_mentions, id=me.data.id, since_id=since_id, max_results=max_results,
                          tweet_fields=["author_id","created_at","public_metrics","text"],
                          expansions=["author_id"], user_fields=["username","name","public_metrics","description"]) 
        tweets = []
        users = {u.id: u for u in getattr(res, 'includes', {}).get('users', [])} if res else {}
        for t in (res.data or [])[::-1]:  # oldest first
            u = users.get(t.author_id)
            tweets.append({
                "id": t.id,
                "text": t.text,
                "created_at": t.created_at,
                "author_id": t.author_id,
                "user": {
                    "id": u.id if u else None,
                    "username": u.username if u else None,
                    "name": u.name if u else None,
                    "followers": (u.public_metrics or {}).get('followers_count') if u else 0,
                    "description": getattr(u, 'description', '') if u else ''
                },
                "metrics": t.public_metrics or {}
            })
        return tweets

    def get_my_followers_count(self) -> int:
        """Return the current user's followers count, or 0 on failure."""
        try:
            me = self._retry(self.client.get_me, user_fields=["public_metrics"])  # type: ignore[arg-type]
            if me and me.data:
                metrics = getattr(me.data, 'public_metrics', None) or {}
                return metrics.get('followers_count', 0)
        except Exception:
            logger.exception("Failed to fetch followers count")
        return 0

    def get_tweet_metrics(self, tweet_id: str) -> Dict[str, int]:
        """Fetch public metrics for a tweet id."""
        try:
            res = self._retry(self.client.get_tweet, id=tweet_id, tweet_fields=["public_metrics"])  # type: ignore[arg-type]
            if res and res.data and getattr(res.data, 'public_metrics', None):
                pm = res.data.public_metrics
                return {
                    'like_count': pm.get('like_count', 0),
                    'retweet_count': pm.get('retweet_count', 0),
                    'reply_count': pm.get('reply_count', 0),
                    'quote_count': pm.get('quote_count', 0),
                }
        except Exception:
            logger.exception("Failed to fetch tweet metrics for %s", tweet_id)
        return {'like_count': 0, 'retweet_count': 0, 'reply_count': 0, 'quote_count': 0}

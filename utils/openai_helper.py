import os
import logging
from typing import Dict
from openai import OpenAI

from config import OPENAI_MODEL

logger = logging.getLogger(__name__)

_client = None

def _get_client():
    global _client
    if _client is None:
        _client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    return _client


def generate_reply(context: Dict) -> str:
    client = _get_client()
    system = (
        "You are a helpful, concise social media assistant for a freelance web developer. "
        "Respond in under 280 characters, add value, avoid sounding spammy, and be friendly."
    )
    user_prompt = f"""
    Craft a reply tweet. Mention: {context.get('mention_text')}
    From user: @{context.get('username')} (followers: {context.get('followers')}) Bio: {context.get('bio')}
    Intent keywords: {', '.join(context.get('keywords', []))}
    Sentiment: {context.get('sentiment_label')} ({context.get('sentiment_score')})
    If the user asks about pricing/services/availability, provide a short helpful answer and offer DM for details.
    """
    try:
        resp = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.7,
            max_tokens=120,
        )
        return resp.choices[0].message.content.strip()
    except Exception:
        logger.exception("OpenAI generation failed")
        return "Thanks for reaching out! I'll DM you more details shortly."

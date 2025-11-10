import json
import logging
import os
import random
from datetime import datetime
from typing import Dict

from PIL import Image, ImageDraw, ImageFont

from config import QUOTES_PATH, QUOTE_HASHTAGS
from utils.twitter_api import TwitterAPI
from utils.database import log_tweet, get_state, set_state

logger = logging.getLogger(__name__)


def _load_quotes() -> Dict[str, list]:
    if not os.path.exists(QUOTES_PATH):
        return {}
    with open(QUOTES_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)


def _pick_quote() -> Dict:
    quotes = _load_quotes()
    if not quotes:
        return {"category": "Motivation", "text": "Keep pushing forward.", "author": "Unknown"}
    categories = list(quotes.keys())
    last_cat = get_state('last_quote_category')
    if last_cat in categories:
        start = (categories.index(last_cat) + 1) % len(categories)
        categories = categories[start:] + categories[:start]
    for cat in categories:
        choices = quotes.get(cat, [])
        if not choices:
            continue
        quote = random.choice(choices)
        quote['category'] = cat
        set_state('last_quote_category', cat)
        return quote
    return {"category": "Motivation", "text": "Stay motivated!", "author": "Unknown"}


def _wrap_text(draw, text, font, max_width):
    words = text.split()
    lines = []
    line = ''
    for w in words:
        test = (line + ' ' + w).strip()
        if draw.textlength(test, font=font) <= max_width:
            line = test
        else:
            lines.append(line)
            line = w
    if line:
        lines.append(line)
    return lines


def _generate_image(quote_text: str, author: str) -> str:
    W, H = 1200, 675
    img = Image.new('RGB', (W, H), color=(20, 24, 28))
    draw = ImageDraw.Draw(img)

    try:
        font_path = ImageFont.truetype("arial.ttf", 48)
        font_author = ImageFont.truetype("arial.ttf", 32)
    except Exception:
        font_path = ImageFont.load_default()
        font_author = ImageFont.load_default()

    margin = 80
    lines = _wrap_text(draw, quote_text, font_path, W - 2 * margin)
    y = H // 3
    for line in lines:
        w = draw.textlength(line, font=font_path)
        draw.text(((W - w) / 2, y), line, font=font_path, fill=(235, 235, 235))
        y += 60

    author_text = f"— {author}"
    aw = draw.textlength(author_text, font=font_author)
    draw.text(((W - aw) / 2, y + 20), author_text, font=font_author, fill=(180, 180, 180))

    out_path = os.path.join(os.path.dirname(QUOTES_PATH), f"quote_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}.png")
    img.save(out_path)
    return out_path


def post_daily_quote():
    tw = TwitterAPI()
    q = _pick_quote()
    text = f"{q['text']} — {q['author']}"
    hashtags = ' '.join(QUOTE_HASHTAGS.get(q['category'], [])[:3])
    caption = f"{text}\n\n{hashtags}"
    img_path = _generate_image(q['text'], q['author'])

    tweet_id = tw.post_tweet(caption, media_path=img_path)
    if tweet_id:
        log_tweet(tweet_id, caption, 'quote', datetime.utcnow())
        logger.info("Posted daily quote %s", tweet_id)
    else:
        logger.error("Failed to post daily quote")

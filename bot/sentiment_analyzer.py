import logging
from typing import Tuple

import nltk
from nltk.sentiment import SentimentIntensityAnalyzer

_logger = logging.getLogger(__name__)
_sia = None


def _ensure_vader():
    global _sia
    try:
        nltk.data.find('sentiment/vader_lexicon.zip')
    except LookupError:
        nltk.download('vader_lexicon')
    if _sia is None:
        _sia = SentimentIntensityAnalyzer()
    return _sia


def analyze_sentiment(text: str) -> Tuple[str, float]:
    sia = _ensure_vader()
    scores = sia.polarity_scores(text or "")
    compound = scores.get('compound', 0.0)
    if compound >= 0.05:
        label = 'positive'
    elif compound <= -0.05:
        label = 'negative'
    else:
        label = 'neutral'
    return label, compound

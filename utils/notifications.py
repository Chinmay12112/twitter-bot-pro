import os
import logging
from datetime import datetime

from config import DATA_DIR

logger = logging.getLogger(__name__)


def escalate(subject: str, details: str):
    os.makedirs(DATA_DIR, exist_ok=True)
    path = os.path.join(DATA_DIR, 'escalations.log')
    with open(path, 'a', encoding='utf-8') as f:
        f.write(f"[{datetime.utcnow().isoformat()}] {subject}\n{details}\n\n")
    logger.info("Escalation recorded: %s", subject)

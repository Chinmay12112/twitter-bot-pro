import logging
import os
from datetime import datetime, time
import pytz
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from dotenv import load_dotenv

from config import POST_TIME, TIMEZONE
from bot.quote_poster import post_daily_quote
from bot.reply_handler import poll_mentions_and_dms
from bot.hashtag_monitor import run_hashtag_monitor
from bot.analytics import generate_daily_report
from utils.database import init_db


def setup_logging():
    from config import LOG_DIR
    os.makedirs(LOG_DIR, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(os.path.join(LOG_DIR, "bot.log")),
            logging.StreamHandler()
        ]
    )


def schedule_jobs():
    scheduler = BackgroundScheduler(timezone=pytz.timezone(TIMEZONE))

    # Daily quote at configured time
    hour, minute = map(int, POST_TIME.split(":"))
    scheduler.add_job(
        post_daily_quote,
        CronTrigger(hour=hour, minute=minute),
        id="daily_quote",
        max_instances=1,
        coalesce=True,
        misfire_grace_time=300,
    )

    # Mentions & DMs polling every minute
    scheduler.add_job(
        poll_mentions_and_dms,
        IntervalTrigger(minutes=1),
        id="mentions_poll",
        max_instances=1,
        coalesce=True,
        misfire_grace_time=60,
    )

    # Hashtag monitor every 5 minutes
    scheduler.add_job(
        run_hashtag_monitor,
        IntervalTrigger(minutes=5),
        id="hashtag_monitor",
        max_instances=1,
        coalesce=True,
        misfire_grace_time=60,
    )

    # Daily analytics report at 23:59 IST
    scheduler.add_job(
        generate_daily_report,
        CronTrigger(hour=23, minute=59),
        id="daily_report",
        max_instances=1,
        coalesce=True,
        misfire_grace_time=300,
    )

    scheduler.start()
    return scheduler


def main():
    load_dotenv()
    setup_logging()
    init_db()
    schedule_jobs()

    logging.info("Twitter bot started. Press Ctrl+C to exit.")
    try:
        import time as _t
        while True:
            _t.sleep(1)
    except KeyboardInterrupt:
        logging.info("Shutting down bot...")


if __name__ == "__main__":
    main()

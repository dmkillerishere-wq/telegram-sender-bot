import asyncio
import logging
import os
from dataclasses import dataclass
from datetime import time
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from dotenv import load_dotenv
from telethon import TelegramClient


@dataclass(frozen=True)
class Config:
    api_id: int
    api_hash: str
    session_name: str
    timezone: ZoneInfo
    send_time: time
    recipients: tuple[str, ...]
    message: str


def load_config() -> Config:
    load_dotenv()

    try:
        api_id = int(os.environ["TELEGRAM_API_ID"])
        api_hash = os.environ["TELEGRAM_API_HASH"].strip()
        session_name = os.getenv("TELEGRAM_SESSION", "telegram_sender").strip()
        timezone = ZoneInfo(os.getenv("TIMEZONE", "UTC").strip())
        hour, minute = (int(part) for part in os.getenv("SEND_TIME", "09:00").split(":"))
        send_time = time(hour=hour, minute=minute)
    except (KeyError, ValueError, ZoneInfoNotFoundError) as exc:
        raise ValueError(
            "Check TELEGRAM_API_ID, TELEGRAM_API_HASH, TIMEZONE, and SEND_TIME (HH:MM)."
        ) from exc

    recipients = tuple(
        item.strip()
        for item in os.getenv("RECIPIENTS", "").split(",")
        if item.strip()
    )
    message = os.getenv("MESSAGE", "").strip()
    if not api_hash or not session_name:
        raise ValueError("TELEGRAM_API_HASH and TELEGRAM_SESSION must not be empty.")
    if not recipients:
        raise ValueError("RECIPIENTS must contain at least one Telegram username or ID.")
    if not message:
        raise ValueError("MESSAGE must not be empty.")

    return Config(api_id, api_hash, session_name, timezone, send_time, recipients, message)


async def send_daily_message(client: TelegramClient, config: Config) -> None:
    """Send one configured message to each explicitly configured recipient."""
    for recipient in config.recipients:
        try:
            entity = await client.get_entity(recipient)
            await client.send_message(entity, config.message)
            logging.info("Sent scheduled message to %s", recipient)
        except Exception:
            # Keep other configured recipients from being skipped on an individual failure.
            logging.exception("Could not send scheduled message to %s", recipient)
        await asyncio.sleep(1)


async def main() -> None:
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s %(message)s",
    )
    config = load_config()

    async with TelegramClient(config.session_name, config.api_id, config.api_hash) as client:
        scheduler = AsyncIOScheduler(timezone=config.timezone)
        scheduler.add_job(
            send_daily_message,
            trigger=CronTrigger(
                hour=config.send_time.hour,
                minute=config.send_time.minute,
                timezone=config.timezone,
            ),
            args=[client, config],
            id="daily-telegram-message",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )
        scheduler.start()
        logging.info(
            "Scheduler started; daily send time is %s in %s.",
            config.send_time.strftime("%H:%M"),
            config.timezone,
        )
        try:
            await asyncio.Event().wait()
        finally:
            scheduler.shutdown(wait=False)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (ValueError, KeyboardInterrupt) as exc:
        if isinstance(exc, ValueError):
            raise SystemExit(str(exc)) from exc

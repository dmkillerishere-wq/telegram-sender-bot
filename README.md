# Telegram Sender Bot

A small Python service that sends one configurable message once per day to a fixed list of Telegram recipients. It uses a Telegram client session and APScheduler; the schedule, timezone, message, and recipients are configured through environment variables.

## Requirements

- Python 3.9 or newer
- Telegram API credentials from [my.telegram.org](https://my.telegram.org)
- Permission from each recipient to message them. Keep the recipient list limited to people who have opted in; do not use this for unsolicited or bulk messaging.

## Setup

1. Create and activate a virtual environment.
2. Install dependencies:

   ```bash
   python -m pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and set your values:

   ```bash
   cp .env.example .env
   ```

4. Start the service:

   ```bash
   python main.py
   ```

On first start, Telethon will prompt for the phone number and login code in the terminal. The local session file is sensitive: do not share it or commit it. The service must stay running for scheduled sends to occur.

## Configuration

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `TELEGRAM_API_ID` | Yes | — | Telegram application API ID. |
| `TELEGRAM_API_HASH` | Yes | — | Telegram application API hash. Treat it as a secret. |
| `TELEGRAM_SESSION` | No | `telegram_sender` | Local Telethon session name. |
| `RECIPIENTS` | Yes | — | Comma-separated usernames or numeric Telegram IDs. Only include recipients who have agreed to receive messages. |
| `MESSAGE` | Yes | — | The message sent to each recipient. |
| `SEND_TIME` | No | `09:00` | Daily local send time in 24-hour `HH:MM` format. |
| `TIMEZONE` | No | `UTC` | IANA timezone, e.g. `America/New_York`. |
| `LOG_LEVEL` | No | `INFO` | Python logging level. |

The job sends sequentially, with a one-second pause between recipients. Individual send failures are logged and do not prevent attempts to other configured recipients. It does not retry failed sends.

## Security

- Keep `.env` and Telethon session files private; both are excluded from Git.
- If credentials or a session file are exposed, revoke/reset them and create a fresh session.
- Review Telegram's terms and applicable laws before using automated messaging.

"""
Standalone Telegram Force-Join Demo
-----------------------------------
This is a separate, minimal bot that only checks membership in two channels.
It does not collect phone numbers, OTPs, Aadhaar details, or other personal data.

Setup:
1. Add this bot as an administrator in both channels.
2. Set BOT_TOKEN as an environment variable.
3. Install dependency: pip install requests
4. Run: python force_join.py

For private channels, replace the @usernames below with numeric channel IDs
and use invite links in JOIN_LINKS.
"""

import os
import time
import requests

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()

REQUIRED_CHANNELS = [
    {
        "chat_id": "@jalimjoker420",
        "join_link": "https://t.me/jalimjoker420",
        "title": "Channel 1",
    },
    {
        "chat_id": "@PANELEMPIRE2",
        "join_link": "https://t.me/PANELEMPIRE2",
        "title": "Channel 2",
    },
]

API = f"https://api.telegram.org/bot{BOT_TOKEN}"


def telegram(method, **kwargs):
    response = requests.post(f"{API}/{method}", data=kwargs, timeout=30)
    response.raise_for_status()
    result = response.json()
    if not result.get("ok"):
        raise RuntimeError(result.get("description", "Telegram API error"))
    return result["result"]


def is_member(user_id, channel_id):
    member = telegram("getChatMember", chat_id=channel_id, user_id=user_id)
    return member.get("status") in ("creator", "administrator", "member") or (
        member.get("status") == "restricted" and member.get("is_member", False)
    )


def missing_channels(user_id):
    missing = []
    for channel in REQUIRED_CHANNELS:
        try:
            if not is_member(user_id, channel["chat_id"]):
                missing.append(channel)
        except Exception:
            # A failed membership check is treated as not verified.
            missing.append(channel)
    return missing


def send_join_prompt(chat_id, missing):
    keyboard = []
    for channel in missing:
        keyboard.append([{
            "text": f"Join {channel['title']}",
            "url": channel["join_link"],
        }])
    keyboard.append([{"text": "I've Joined — Check Again", "callback_data": "check_join"}])

    telegram(
        "sendMessage",
        chat_id=chat_id,
        text="Please join both required channels, then tap “I've Joined — Check Again”.",
        reply_markup=__import__("json").dumps({"inline_keyboard": keyboard}),
    )


def send_welcome(chat_id):
    telegram(
        "sendMessage",
        chat_id=chat_id,
        text="Membership verified. Welcome! This demo bot only demonstrates the join check.",
    )


def handle_update(update):
    if "message" in update:
        message = update["message"]
        chat_id = message["chat"]["id"]
        user_id = message["from"]["id"]
        if (message.get("text") or "").startswith("/start"):
            missing = missing_channels(user_id)
            if missing:
                send_join_prompt(chat_id, missing)
            else:
                send_welcome(chat_id)

    elif "callback_query" in update:
        query = update["callback_query"]
        user_id = query["from"]["id"]
        chat_id = query["message"]["chat"]["id"]
        telegram("answerCallbackQuery", callback_query_id=query["id"])

        missing = missing_channels(user_id)
        if missing:
            send_join_prompt(chat_id, missing)
        else:
            send_welcome(chat_id)


def main():
    if not BOT_TOKEN:
        raise SystemExit("Set the BOT_TOKEN environment variable before running.")

    offset = 0
    while True:
        try:
            updates = telegram("getUpdates", offset=offset, timeout=25)
            for update in updates:
                offset = update["update_id"] + 1
                handle_update(update)
        except KeyboardInterrupt:
            break
        except Exception as exc:
            print(f"Polling error: {exc}")
            time.sleep(3)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Interactive Telegram login for the Windows MCP server.

Run this once in a normal terminal (NOT from MCP — stdin there is the
protocol pipe):   python login.py

It asks for api_id/api_hash (https://my.telegram.org/apps — create an app
there), your phone number, then the login code Telegram sends you (and your
2FA password if you have one). On success it saves:
  data/telegram.env   api_id/api_hash for server.py
  data/telegram.session  Telethon session — this file IS full access to your
                         account. Never share it, never commit it.

Re-run login.py any time the session expires (Telegram revoked it, password
changed, etc.). Delete data/ to forget this machine completely.
"""

import asyncio
import getpass
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA_DIR = HERE / "data"


def ask(label, secret=False):
    value = (getpass.getpass(label) if secret else input(label)).strip()
    return value


async def main():
    try:
        from telethon import TelegramClient
    except ImportError:
        print("telethon is not installed. Run: pip install -r requirements.txt")
        return 1

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    env_path = DATA_DIR / "telegram.env"
    saved = {}
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                saved[k.strip()] = v.strip()

    api_id = os.environ.get("TELEGRAM_API_ID") or saved.get("TELEGRAM_API_ID") or ""
    api_hash = os.environ.get("TELEGRAM_API_HASH") or saved.get("TELEGRAM_API_HASH") or ""
    if not api_id:
        print("Get api_id/api_hash at https://my.telegram.org/apps "
              "(API development tools -> create an application).")
        api_id = ask("api_id: ")
    if not api_hash:
        api_hash = ask("api_hash: ", secret=True)
    if not api_id or not api_hash or not api_id.isdigit():
        print("api_id must be a number and api_hash must not be empty.")
        return 1

    session = os.environ.get("TELEGRAM_SESSION") or saved.get("TELEGRAM_SESSION") or str(DATA_DIR / "telegram")
    phone = os.environ.get("TELEGRAM_PHONE") or saved.get("TELEGRAM_PHONE") or None
    if not phone:
        phone = ask("phone (intl, e.g. +7912...): ")

    # Persist credentials before logging in, so a failed/interrupted attempt
    # does not make you re-enter api_id/api_hash next time.
    env_path.write_text(
        f"TELEGRAM_API_ID={api_id}\n"
        f"TELEGRAM_API_HASH={api_hash}\n"
        f"TELEGRAM_SESSION={session}\n"
        f"TELEGRAM_PHONE={phone}\n",
        encoding="utf-8",
    )

    client = TelegramClient(session, int(api_id), api_hash)

    def code_callback():
        return ask("login code from Telegram app/SMS: ")

    def password_callback():
        return getpass.getpass("two-step verification password: ")

    # Telethon >= 1.36: start(phone=..., password=callable, code_callback=...)
    await client.start(
        phone=phone,
        password=password_callback,
        code_callback=code_callback,
    )
    me = await client.get_me()
    await client.disconnect()

    env_path.write_text(
        f"TELEGRAM_API_ID={api_id}\n"
        f"TELEGRAM_API_HASH={api_hash}\n"
        f"TELEGRAM_SESSION={session}\n"
        f"TELEGRAM_PHONE={phone}\n",
        encoding="utf-8",
    )
    name = getattr(me, "first_name", None) or getattr(me, "username", None) or "?"
    print(f"Logged in as {name} (id {me.id}).")
    print(f"Session: {session}.session")
    print(f"Credentials: {env_path}")
    print("Now register server.py in OpenCode (see README.md) and run /reload.")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))

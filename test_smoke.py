#!/usr/bin/env python3
"""Smoke test without real Telegram credentials.

Verifies: MCP initialize/tools/list over stdio, the Windows catalog subset,
telegram_status degrading honestly when not logged in, and the pure
serialization helpers. Run: python test_smoke.py
"""
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

for key in ("TELEGRAM_API_ID", "TELEGRAM_API_HASH", "TELEGRAM_PHONE"):
    os.environ.pop(key, None)
os.environ["TELEGRAM_SESSION"] = str(Path(os.environ.get("TEMP", HERE)) / "telegram-wm-smoke-session")

import server  # noqa: E402


def check(condition, label):
    print(("ok  " if condition else "FAIL"), label)
    if not condition:
        raise SystemExit(1)


def main():
    # Pure helpers
    chats = [
        {"id": "1", "title": "Mom", "username": "mom"},
        {"id": "2", "title": "Mom's Work", "username": None},
        {"id": "3", "title": "Work Team", "username": "workteam"},
    ]
    check(len(server.match_title(chats, "mom")) == 1, "exact title beats substring")
    check(len(server.match_title(chats, "Work")) == 2, "substring matches both")

    msg = SimpleNamespace(
        id=42,
        date=SimpleNamespace(timestamp=lambda: 1700000000.0),
        out=True,
        message="hello",
        sender=SimpleNamespace(id=7, first_name="Ann", last_name=None, username="ann", title="Ann"),
        sender_id=7,
        reply_to_msg_id=41,
        views=10,
        forwards=0,
        edit_date=None,
        media=None,
        reactions=None,
        file=None,
    )
    out = server.message_json(msg)
    check(out["id"] == 42 and out["outgoing"] and out["reply_to"] == 41, "message_json basics")
    check(out["from"]["title"] == "Ann", "message_json sender")

    # MCP over stdio, no credentials: must list tools and fail calls honestly.
    env = dict(os.environ)
    env["TELEGRAM_API_ID"] = ""
    env["TELEGRAM_API_HASH"] = ""
    env["TELEGRAM_ENV_FILE"] = str(Path(os.environ.get("TEMP", HERE)) / "telegram-wm-nonexistent.env")
    proc = subprocess.Popen(
        [sys.executable, str(HERE / "server.py")],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        env=env,
    )
    nid = [0]

    def send(method, params=None, notify=False):
        nid[0] += 1
        m = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            m["params"] = params
        if not notify:
            m["id"] = nid[0]
        proc.stdin.write(json.dumps(m) + "\n")
        proc.stdin.flush()
        if notify:
            return None
        return json.loads(proc.stdout.readline())

    init = send("initialize", {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "smoke", "version": "0"}})
    check("result" in init, "initialize")
    send("notifications/initialized", {}, notify=True)

    tools = send("tools/list")["result"]["tools"]
    names = [t["name"] for t in tools]
    check("send_message" in names and "search_messages" in names, "core tools present")
    check("read_messages" in names and "list_chats" in names, "read tools present")
    check("open_chat" not in names and "ui_snapshot" not in names, "mac-only tools absent")
    check(not any(n.startswith("loom_") or n.startswith("addon_") for n in names), "loom/addon absent")
    check(len(names) == len(server.SUPPORTED) + 1, f"tool count = SUPPORTED + status ({len(names)})")

    status = send("tools/call", {"name": "telegram_status", "arguments": {}})["result"]
    text = status["content"][0]["text"]
    check(status.get("isError") is False, "telegram_status itself does not error")
    check('"authorized": false' in text, "status reports not authorized without creds")
    check("login.py" in text, "status tells user to run login.py")

    call = send("tools/call", {"name": "list_chats", "arguments": {"limit": 3}})["result"]
    check(call.get("isError") is True, "list_chats without login is an error result")
    check("login" in call["content"][0]["text"].casefold(), "error explains login step")

    proc.stdin.close()
    proc.wait(timeout=10)
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())

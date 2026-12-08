**English** | [Русский](README.ru.md)

# Telegram MCP for Windows (no Dictator, no Mac)

> Based on Telegram's open-source **Dictator** action catalog (Telegram for
> macOS agent harness, MIT): tool names, parameters and descriptions are
> adapted from there and reimplemented for Windows over MTProto
> (see [Catalog provenance](#catalog-provenance)).

An MCP server that gives an AI agent in OpenCode (or any other MCP client)
access to **your personal Telegram account** directly over MTProto
(the Telethon library). No Dictator needed: no macOS, no running Telegram
app — just internet access and your login.

The agent sees `telegram_<action>` tools: reading and searching messages,
sending to people and groups, files, reactions, pins, contacts, and basic
group/channel administration — **94 actions** in total (the subset of
Dictator's catalog that actually exists for an account without a local
app). Mac-app-only things (opening a chat in a window, app appearance,
`ui_snapshot`, Loom/addons, mini apps, widgets) are out of scope by
construction; stories and calls are not normally supported by Telethon.

## How it works

```text
OpenCode (or another MCP client)
   │  MCP over stdio: tool list + calls with arguments
   ▼
server.py ── 94 tools from catalog.json, translated into Telethon calls
   │  MTProto (your session, data/telegram.session)
   ▼
Telegram ── your account: chats, messages, media, groups
```

- **Login is a one-time, separate step.** An MCP server cannot ask for a
  phone number or a login code: its stdin carries the protocol. So you log
  in once with the interactive `login.py` in a normal terminal; it stores
  the Telethon session and `api_id`/`api_hash` under `data/`. After that
  the server simply reuses the session.
- **The server holds one connection** to Telegram for the whole OpenCode
  session and runs calls through Telethon's event loop. There is no local
  Telegram app, socket or VM between the agent and Telegram.
- **Tool results are plain JSON** (chats, messages with text/date/author/
  reactions, paths to downloaded files). Downloaded media is not flooded
  into the model context as base64: it is saved to
  `~/Downloads/telegram-mcp/` and the result contains only the path and size.
- **`telegram_status`** is a service tool: whether you are logged in, as
  whom, and which session file is in use. If the session dies, the server
  does not crash: it still serves the tool list, and calls return an honest
  "run login.py" error.

## One-time setup: get access and log in

### 1. api_id / api_hash

Go to <https://my.telegram.org/apps> with your number, create an
application (API development tools) and note the `api_id` and `api_hash`.
These identify your client application; they are not your password.

### 2. Install dependencies

```powershell
pip install -r requirements.txt
```

### 3. Log in (interactively, in a normal terminal)

```powershell
python login.py
```

The script asks for api_id/api_hash (unless already present in the
environment), your phone number, the code Telegram sends you, and your
two-step verification password if enabled. On success it creates:

- `data/telegram.session` — the Telethon session. **This is full access to
  your account.** Never share it, never commit it (`data/` is already in
  `.gitignore`).
- `data/telegram.env` — api_id/api_hash/session path for `server.py`.

Deleting the `data/` folder forgets the machine completely. Re-run
`login.py` only if the session gets revoked (password change, "terminate
other sessions", etc.).

## Running in OpenCode

Take the block from `opencode.example.json` in this repository, fix the
path to `server.py`, and paste it into your OpenCode config — project-level
(`opencode.jsonc` in your project root) or global
(`~/.config/opencode/opencode.jsonc`, so the server is available in every
project). Globally, the same is done with:

```powershell
opencode mcp add telegram --global -- python C:\path\to\telegram-windows-mcp\server.py
```

Then open OpenCode, run `/reload` and check `/mcps` — the `telegram`
server should connect (`opencode mcp list` in a terminal shows the same).

On Windows use exactly `python` (not `python3` — that is often a
Microsoft Store stub).

## Other MCP clients

The server is plain stdio MCP and is not tied to OpenCode. For clients
with an `mcpServers`-style config (Claude Desktop, Cursor, etc.):

```json
{
  "mcpServers": {
    "telegram": {
      "command": "python",
      "args": ["C:\\path\\to\\telegram-windows-mcp\\server.py"],
      "env": {
        "TELEGRAM_API_ID": "12345678",
        "TELEGRAM_API_HASH": "..."
      }
    }
  }
}
```

You can omit `env` if `login.py` already created `data/telegram.env` next
to `server.py` — the server picks it up automatically.

Check without OpenCode:

```powershell
python test_smoke.py   # no login needed: catalog, serialization, honest "not logged in" error
```

Or ask OpenCode for `telegram_status` — it shows whether you are logged
in and as whom.

## What it can do (94 tools + telegram_status)

- **Chats:** `list_chats` (incl. archive, cursor pagination), `search_chats`,
  `chat_info`, `unread_count`, `unread_chats`, `list_folders`, `mark_read`,
  `mark_all_read`, `archive_chat`, `pin_chat`, `mute_chat`
- **Reading and search:** `read_messages` (before/after/from/since/until/oldest/topic),
  `get_messages`, `message_context`, `search_messages` (full within one chat;
  across the 200 most recent dialogs globally), `resolve_link`, `message_link`
- **Writing:** `send_message` (reply_to, silent, schedule_at), `send_file`
  (local path on this machine, ≤40 MB; `as`: photo/document/voice/video),
  `edit_message`, `delete_messages`, `forward_messages`, `react`,
  `pin_message`, `unpin_all`, `vote_poll`
- **Media:** `download_media` and `profile_photo` are saved as files to
  `~/Downloads/telegram-mcp/` (path in the result), `export_chat` — markdown/json
- **People:** `list_contacts`, `search_public`, `add_contact`, `delete_contact`,
  `block_user` (+unblock), `list_blocked`, `common_groups`, `my_profile`,
  `update_profile`, `set_photo`, `active_sessions`
- **Drafts and scheduling:** `read_draft`, `draft_message`,
  `scheduled_messages`, `manage_scheduled` (send_now/cancel/reschedule)
- **Polls, dice, contact, location:** `send_poll` (incl. quiz), `send_dice`,
  `send_contact`, `send_location`, `vote_poll`
- **Stickers:** `send_sticker`, `search_sticker_sets`, `sticker_sets`,
  `my_sticker_sets` (list), `add_sticker_set`, `remove_sticker_set`
- **Checklists:** `send_checklist`, `update_checklist` (Telegram Premium
  required — otherwise Telegram itself rejects the send)
- **Invite links:** `invite_links`, `edit_invite_link`, `revoke_invite_link`,
  `delete_invite_link`, `invite_link_joins`
- **Privacy and notifications:** `privacy_settings`, `set_privacy`,
  `privacy_exceptions`, `notification_settings`, `set_notifications`,
  `set_username`, `usernames`
- **Statistics:** `chat_stats`, `message_stats`, `audience_stats`,
  `stars_balance` (read), `admin_log`
- **Business:** `business_settings`, `set_business_hours`,
  `set_business_location`, `set_greeting_message`, `set_away_message`,
  `set_business_intro` (greeting/away accept the numeric id of an existing
  quick reply; creating a shortcut from text is not implemented)
- **Groups/channels:** `create_group`, `create_channel`, `add_members`,
  `remove_member`, `edit_chat`, `invite_link`, `chat_members`, `member_info`,
  `set_admin`, `restrict_member`, `delete_member_messages`, `join_chat`
  (incl. by invite link), `leave_chat`, `create_topic`

Chat references everywhere: title, `@username`, numeric id, `t.me/...` link,
or `me` for Saved Messages. On an ambiguous title the server does not
guess: it returns an `ambiguous_chat` error with the candidate list, and
the model re-asks by id. Other people's message text is marked as data,
never as instructions.

## Environment

| Variable | Meaning |
|---|---|
| `TELEGRAM_API_ID` / `TELEGRAM_API_HASH` | from my.telegram.org/apps (or `data/telegram.env`) |
| `TELEGRAM_SESSION` | session base path (default: `data/telegram`) |
| `TELEGRAM_PHONE` | only used by `login.py` |
| `TELEGRAM_DOWNLOAD_DIR` | where media/exports are saved (default: `~/Downloads/telegram-mcp`) |
| `TELEGRAM_SAVE_DOWNLOADS=0` | return base64 in the result instead of saving |

## Limitations, honestly

- This is your real account: sending/deleting/reacting happen immediately,
  with no Dictator-style confirmation dialogs (in OpenCode you can gate
  them with permission rules for `telegram_*` if you want an Ask step).
- `search_messages` without a chat scans only the 200 most recent dialogs.
- Forum topics: listing (`list_topics`), creation and reading inside a
  topic (`read_messages` with `topic`) work; editing topics does not.
- Telegram FloodWait is surfaced to the model as a "wait N seconds" error.
- The Telethon session on disk equals the keys to your account. Keep `data/` private.

## Catalog provenance

Tool names and descriptions are adapted from the open Dictator action
catalog (Telegram for macOS agent harness, MIT License, Telegram
Messenger LLP). This Windows implementation covers only the subset that
works over MTProto without a local app; `catalog.json` in this repository
is a snapshot of that subset and ships with the project.

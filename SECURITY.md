# Security

This server logs in to **your own Telegram account** over MTProto (Telethon).
Treat these files as equivalent to your Telegram password:

- `data/telegram.session*` — the Telethon session (full account access)
- `data/telegram.env` — your `api_id` / `api_hash`

Rules:

- Never commit `data/` to git (it is covered by `.gitignore`), never share
  these files, never paste `api_hash` into issues, chats or screenshots.
- If a session file leaks, revoke it immediately: Telegram app →
  Settings → Devices → terminate that session, then re-run `python login.py`.
- Run the server only on your own machine and only with your own account.
  Automating a personal account may violate Telegram's Terms of Service and
  carries a risk of account restrictions — that risk is yours.
- Prefer an OpenCode permission rule / approval step for write tools
  (`send_message`, `delete_messages`, ...) if you want a human in the loop;
  by default an MCP client can call them without extra confirmation here.

Found a leak of someone's session/api_hash in this repo's history? Open an
issue (without attaching the secret itself) so it can be rotated.

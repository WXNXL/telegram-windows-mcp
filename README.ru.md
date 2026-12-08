[English](README.md) | **Русский**

# Telegram MCP для Windows (без Dictator и без Mac)

> Основа — открытый каталог действий **Dictator** от Telegram (Telegram for
> macOS agent harness, MIT): имена инструментов, параметры и описания взяты
> оттуда и адаптированы под Windows/MTProto (см. раздел «Происхождение каталога»).

MCP-сервер, который даёт ИИ-агенту в OpenCode (и любому другому
MCP-клиенту) доступ к **твоему личному Telegram-аккаунту** напрямую по
MTProto (библиотека Telethon). Dictator не нужен: ни macOS, ни запущенного
приложения Telegram — только доступ в интернет и твой логин.

Агент видит инструменты `telegram_<действие>`: чтение и поиск сообщений,
отправка себе/людям/в группы, файлы, реакции, закреп, контакты, базовое
администрирование групп и каналов — всего **94 действия** (подмножество
каталога Dictator, которое реально существует для аккаунта без локального
приложения). Mac-специфичные вещи (открыть чат в окне, внешний вид
приложения, `ui_snapshot`, Loom/addons, мини-аппы, виджеты) сюда не входят
в принципе; сторис и звонки Telethon нормально не умеет.

## Как это работает

```text
OpenCode (или другой MCP-клиент)
   │  MCP по stdio: список инструментов + вызовы с аргументами
   ▼
server.py ── 94 инструмента из catalog.json, трансляция вызовов в Telethon
   │  MTProto (твоя сессия, data/telegram.session)
   ▼
Telegram ── твой аккаунт: чаты, сообщения, медиа, группы
```

- **Логин — один раз, отдельно.** MCP-сервер не может спрашивать телефон и
  код: его stdin занят протоколом. Поэтому вход делается интерактивным
  скриптом `login.py` в обычном терминале; он сохраняет сессию Telethon и
  `api_id`/`api_hash` в `data/`. Дальше сервер просто переиспользует сессию.
- **Сервер держит одно соединение** с Telegram на всё время работы
  OpenCode и выполняет вызовы по одному через свой event-loop Telethon.
  Никакого промежуточного приложения, сокета или ВМ между агентом и Telegram нет.
- **Ответы инструментов** — обычный JSON (чаты, сообщения с текстом/датой/
  автором/реакциями, пути к скачанным файлам). Скачанные медиа не летят
  base64 в контекст: сохраняются в `~/Downloads/telegram-mcp/`, в ответе
  только путь и размер.
- **`telegram_status`** — служебный инструмент: залогинен ли ты, от какого
  аккаунта, какой файл сессии используется. Если сессия протухла, сервер
  не падает: список инструментов отдаёт, а вызовы возвращают честную
  ошибку «run login.py».

## Один раз: получить доступ и войти

### 1. api_id / api_hash

Зайди на <https://my.telegram.org/apps> под своим номером, создай приложение
(API development tools) и запиши `api_id` и `api_hash`. Это идентификаторы
твоего клиентского приложения, не пароль.

### 2. Установить зависимости

```powershell
pip install -r requirements.txt
```

### 3. Войти (интерактивно, в обычном терминале)

```powershell
python login.py
```

Скрипт спросит api_id/api_hash (если их ещё нет в окружении), номер телефона,
код, который Telegram пришлёт в приложение/SMS, и пароль двухшаговой защиты,
если включён. После успеха создаёт:

- `data/telegram.session` — сессия Telethon. **Это полный доступ к твоему
  аккаунту.** Не шарить, не коммитить (папка `data/` уже в `.gitignore`).
- `data/telegram.env` — api_id/api_hash/путь сессии для `server.py`.

Удаление папки `data/` полностью забывает машину. Повторный запуск `login.py`
нужен, только если сессию отзовут (смена пароля, «завершить чужие сессии» и т.д.).

## Запуск в OpenCode

Возьми блок из `opencode.example.json` этого репозитория, поправь путь к
`server.py` на свою папку и вставь в конфиг OpenCode — проектный
(`opencode.jsonc` в корне твоего проекта) или глобальный
(`~/.config/opencode/opencode.jsonc` — тогда сервер будет доступен во всех
проектах). Глобально это же делается командой:

```powershell
opencode mcp add telegram --global -- python C:\path\to\telegram-windows-mcp\server.py
```

После этого открой OpenCode, сделай `/reload` и проверь `/mcps` — сервер
`telegram` должен подключиться (`opencode mcp list` в терминале покажет то же).

```jsonc
{
  "mcp": {
    "servers": {
      "telegram": {
        "type": "local",
        "protocol": "legacy",
        "command": ["python", "C:\\path\\to\\telegram-windows-mcp\\server.py"],
        "environment": {
          "TELEGRAM_API_ID": "{env:TELEGRAM_API_ID}",
          "TELEGRAM_API_HASH": "{env:TELEGRAM_API_HASH}"
        }
      }
    }
  }
}
```

На Windows именно `python` (а не `python3` — это часто заглушка Microsoft Store).

## Другие MCP-клиенты

Сервер — обычный stdio MCP, не привязан к OpenCode. Для клиентов с
конфигом вида `mcpServers` (Claude Desktop, Cursor и т.п.):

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

`env` можно не заполнять, если `login.py` уже создал `data/telegram.env`
рядом с `server.py` — сервер сам его подхватит.

Проверка без OpenCode:

```powershell
python test_smoke.py   # без логина: каталог, сериализация, честная ошибка «не залогинен»
```

Или спроси в OpenCode `telegram_status` — покажет, залогинен ли ты и от кого.

## Что умеет (94 инструмента + telegram_status)

- **Чаты:** `list_chats` (в т.ч. archive, курсорная пагинация), `search_chats`,
  `chat_info`, `unread_count`, `unread_chats`, `list_folders`, `mark_read`,
  `mark_all_read`, `archive_chat`, `pin_chat`, `mute_chat`
- **Чтение и поиск:** `read_messages` (before/after/from/since/until/oldest),
  `get_messages`, `message_context`, `search_messages` (по чату — полностью,
  глобально — по 200 последним диалогам), `resolve_link`, `message_link`
- **Отправка:** `send_message` (reply_to, silent, schedule_at), `send_file`
  (локальный путь на этой машине, ≤40 МБ; `as`: photo/document/voice/video),
  `edit_message`, `delete_messages`, `forward_messages`, `react`,
  `pin_message`, `unpin_all`, `vote_poll`
- **Медиа:** `download_media` и `profile_photo` сохраняются файлом в
  `~/Downloads/telegram-mcp/` (путь — в ответе), `export_chat` — markdown/json
- **Люди:** `list_contacts`, `search_public`, `add_contact`, `delete_contact`,
  `block_user` (+unblock), `list_blocked`, `common_groups`, `my_profile`,
  `update_profile`, `set_photo`, `active_sessions`
- **Черновики и расписание:** `read_draft`, `draft_message`,
  `scheduled_messages`, `manage_scheduled` (send_now/cancel/reschedule)
- **Опросы, dice, контакт, гео:** `send_poll` (в т.ч. квиз), `send_dice`,
  `send_contact`, `send_location`, `vote_poll`
- **Стикеры:** `send_sticker`, `search_sticker_sets`, `sticker_sets`,
  `my_sticker_sets` (список), `add_sticker_set`, `remove_sticker_set`
- **Чеклисты:** `send_checklist`, `update_checklist` (нужен Telegram Premium —
  иначе сервер сам отклонит)
- **Ссылки-приглашения:** `invite_links`, `edit_invite_link`,
  `revoke_invite_link`, `delete_invite_link`, `invite_link_joins`
- **Приватность и уведомления:** `privacy_settings`, `set_privacy`,
  `privacy_exceptions`, `notification_settings`, `set_notifications`,
  `set_username`, `usernames`
- **Статистика:** `chat_stats`, `message_stats`, `audience_stats`,
  `stars_balance` (чтение), `admin_log`
- **Бизнес:** `business_settings`, `set_business_hours`,
  `set_business_location`, `set_greeting_message`, `set_away_message`,
  `set_business_intro` (greeting/away принимают числовой id готового
  quick-reply; создание shortcut из текста не реализовано)
- **Группы/каналы:** `create_group`, `create_channel`, `add_members`,
  `remove_member`, `edit_chat`, `invite_link`, `chat_members`, `member_info`,
  `set_admin`, `restrict_member`, `delete_member_messages`, `join_chat`
  (в т.ч. по инвайт-ссылке), `leave_chat`, `create_topic`

Ссылки на чаты: название, `@username`, числовой id, `t.me/...` или `me`
для Saved Messages. При неоднозначном названии сервер не гадает, а
возвращает `ambiguous_chat` со списком кандидатов — модель переспросит по id.
Тексты чужих сообщений помечаются как данные, а не инструкции.

## Окружение

| Переменная | Смысл |
|---|---|
| `TELEGRAM_API_ID` / `TELEGRAM_API_HASH` | из my.telegram.org/apps (или `data/telegram.env`) |
| `TELEGRAM_SESSION` | база пути сессии (по умолчанию `data/telegram`) |
| `TELEGRAM_PHONE` | только для `login.py` |
| `TELEGRAM_DOWNLOAD_DIR` | куда складывать медиа/экспорты (по умолчанию `~/Downloads/telegram-mcp`) |
| `TELEGRAM_SAVE_DOWNLOADS=0` | возвращать base64 в ответе вместо сохранения |

## Ограничения и честность

- Это твой настоящий аккаунт: отправка/удаление/реакции выполняются сразу,
  без подтверждений Dictator (в OpenCode их можно прикрыть permission-правилами
  для `telegram_*`, если хочется Ask перед отправкой).
- Глобальный `search_messages` без чата сканирует только последние 200 диалогов.
- Форум-топики: список (`list_topics`), создание и чтение внутри топика
  (`read_messages` с параметром `topic`) работают; редактирование топиков нет.
- FloodWait Telegram обрабатывается сообщением модели «подожди N секунд».
- Сессия Telethon на диске = ключи от аккаунта. Держи `data/` при себе.

## Происхождение каталога

Имена инструментов и их описания адаптированы из открытого каталога действий
Dictator (Telegram for macOS agent harness, MIT, Telegram Messenger LLP) —
в этой Windows-версии реализовано только то подмножество, что работает по
MTProto без локального приложения. Файл `catalog.json` — снимок этого
подмножества, поставляется вместе с репозиторием.

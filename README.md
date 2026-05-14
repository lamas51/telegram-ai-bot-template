# telegram-ai-bot-template

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Production-ready Telegram bot template — aiogram 3, OpenAI **or** Claude, per-user conversation memory, graceful shutdown.

## Features

- aiogram 3 (async, no threads, no busy loops)
- Pluggable provider: OpenAI or Anthropic Claude via a single `AIClient` interface
- Per-user rolling memory (in-process)
- "Typing…" indicator while the model is generating
- Automatic splitting of replies above Telegram's 4096 character limit
- Exponential-backoff retries on rate limits, API errors, and timeouts
- SIGTERM / SIGINT shutdown — flushes the dispatcher and closes the bot session
- Typed config with `pydantic-settings` — fails fast on missing keys
- One-file Dockerfile (multi-stage, non-root) + compose

## Demo

![Demo screenshot](docs/demo.png)
<!-- TODO: Add screenshot after first run -->

## Quickstart

```bash
git clone https://github.com/lamas51/telegram-ai-bot-template.git
cd telegram-ai-bot-template
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # fill in TELEGRAM_BOT_TOKEN and your provider key
python bot.py
```

## Configuration

All settings are read from environment variables (or a local `.env`).

| Variable                | Default                | Purpose                                            |
| ----------------------- | ---------------------- | -------------------------------------------------- |
| `TELEGRAM_BOT_TOKEN`    | —                      | BotFather token (required)                         |
| `AI_PROVIDER`           | `openai`               | `openai` or `anthropic`                            |
| `OPENAI_API_KEY`        | —                      | Required when provider is `openai`                 |
| `OPENAI_MODEL`          | `gpt-4o-mini`          | OpenAI chat model                                  |
| `ANTHROPIC_API_KEY`     | —                      | Required when provider is `anthropic`              |
| `ANTHROPIC_MODEL`       | `claude-sonnet-4-6`    | Anthropic model                                    |
| `SYSTEM_PROMPT`         | `You are a helpful…`   | System prompt sent on every call                   |
| `MAX_HISTORY_MESSAGES`  | `20`                   | Rolling window per user (min 2, max 200)           |
| `LOG_LEVEL`             | `INFO`                 | Standard Python log level                          |

## Architecture

```
 Telegram update ──▶ bot.py (Dispatcher)
                       │
                       ▼
                  handlers.py
                       │
              ┌────────┴────────┐
              ▼                 ▼
         memory.py         ai_client.py ──▶ OpenAI / Anthropic
       (rolling deque)     (retry + timeout)
```

`bot.py` wires everything up and runs the polling loop. `handlers.py` only knows about `AIClient` and `ConversationMemory` interfaces — swap either out without touching the routing layer.

## Deployment

### systemd (single host)

```ini
# /etc/systemd/system/telegram-ai-bot.service
[Unit]
Description=Telegram AI bot
After=network-online.target

[Service]
WorkingDirectory=/srv/telegram-ai-bot
EnvironmentFile=/srv/telegram-ai-bot/.env
ExecStart=/srv/telegram-ai-bot/.venv/bin/python bot.py
Restart=on-failure
RestartSec=5
User=bot

[Install]
WantedBy=multi-user.target
```

### Docker

```bash
docker compose up -d --build
docker compose logs -f
```

## Customizing

- **Change the system prompt** — set `SYSTEM_PROMPT` in `.env`, or override in `bot.py` per-handler.
- **Add a new command** — add a handler in `handlers.py` decorated with `@router.message(Command("yours"))`.
- **Persist memory** — replace `ConversationMemory` with a Redis- or Postgres-backed implementation that returns `List[Message]`.
- **Add a new provider** — implement `AIClient.chat()` and register it in `create_ai_client()`.

## License

MIT. See [LICENSE](LICENSE).

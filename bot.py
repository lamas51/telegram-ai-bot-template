import asyncio
import logging
import signal
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from ai_client import create_ai_client
from config import settings
from handlers import register
from memory import ConversationMemory


def setup_logging(level: str) -> None:
    logging.basicConfig(
        level=level.upper(),
        format="%(asctime)s %(levelname)s %(name)s — %(message)s",
        stream=sys.stdout,
    )


async def main() -> None:
    setup_logging(settings.log_level)
    log = logging.getLogger("bot")

    memory = ConversationMemory(max_messages=settings.max_history_messages)
    ai = create_ai_client(
        settings.ai_provider,
        openai_api_key=settings.openai_api_key,
        anthropic_api_key=settings.anthropic_api_key,
        openai_model=settings.openai_model,
        anthropic_model=settings.anthropic_model,
    )

    bot = Bot(settings.telegram_bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()
    dp.include_router(register(memory, ai, settings.system_prompt))

    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop.set)

    log.info("starting polling (provider=%s)", settings.ai_provider)
    polling = asyncio.create_task(dp.start_polling(bot, handle_signals=False))
    await stop.wait()
    log.info("shutdown signal received, stopping")
    await dp.stop_polling()
    await polling
    await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())

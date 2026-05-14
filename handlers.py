import logging

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message as TGMessage
from aiogram.utils.chat_action import ChatActionSender

from ai_client import AIClient, AIError
from memory import ConversationMemory

logger = logging.getLogger(__name__)
router = Router()

TELEGRAM_MAX_LEN = 4096


def split_long_message(text: str, max_length: int = 4000) -> list[str]:
    """Split a long string into Telegram-safe chunks.

    Tries paragraph (\\n\\n) and line (\\n) boundaries before hard-cutting on
    `max_length`, so chunks stay readable. `max_length` defaults to 4000 to
    leave headroom below Telegram's 4096 character limit.
    """
    if max_length <= 0 or max_length > TELEGRAM_MAX_LEN:
        raise ValueError(f"max_length must be in 1..{TELEGRAM_MAX_LEN}")
    if len(text) <= max_length:
        return [text]

    chunks: list[str] = []
    remaining = text
    while len(remaining) > max_length:
        window = remaining[:max_length]
        cut = window.rfind("\n\n")
        if cut < max_length // 2:
            cut = window.rfind("\n")
        if cut < max_length // 2:
            cut = window.rfind(" ")
        if cut <= 0:
            cut = max_length
        chunks.append(remaining[:cut].rstrip())
        remaining = remaining[cut:].lstrip()
    if remaining:
        chunks.append(remaining)
    return chunks


WELCOME = (
    "👋 I'm an AI assistant bot.\n\n"
    "Just send me any message and I'll reply.\n\n"
    "Commands:\n"
    "• /reset — clear our conversation\n"
    "• /help — show this help"
)


def register(memory: ConversationMemory, ai: AIClient, system_prompt: str) -> Router:

    @router.message(CommandStart())
    async def start(message: TGMessage) -> None:
        await message.answer(WELCOME)

    @router.message(Command("help"))
    async def help_(message: TGMessage) -> None:
        await message.answer(WELCOME)

    @router.message(Command("reset"))
    async def reset(message: TGMessage) -> None:
        if message.from_user:
            memory.clear(message.from_user.id)
        await message.answer("Memory cleared. Fresh start ✅")

    @router.message(F.text)
    async def text(message: TGMessage) -> None:
        if not message.from_user or not message.text:
            return
        user_id = message.from_user.id
        memory.add_user_message(user_id, message.text)
        async with ChatActionSender.typing(bot=message.bot, chat_id=message.chat.id):
            try:
                reply = await ai.chat(memory.get_history(user_id), system_prompt)
            except AIError:
                logger.exception("AI provider failed for user %s", user_id)
                await message.answer(
                    "I couldn't reach the model right now. Please try again in a moment."
                )
                return
        if not reply.strip():
            await message.answer("…I got an empty answer. Try rephrasing?")
            return
        memory.add_assistant_message(user_id, reply)
        for chunk in split_long_message(reply):
            await message.answer(chunk)

    return router

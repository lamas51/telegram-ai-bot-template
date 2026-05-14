import logging

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message as TGMessage

from ai_client import AIClient, AIError
from memory import ConversationMemory

logger = logging.getLogger(__name__)
router = Router()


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
        try:
            reply = await ai.chat(memory.get_history(user_id), system_prompt)
        except AIError as exc:
            logger.exception("AI provider failed for user %s", user_id)
            await message.answer(
                "I couldn't reach the model right now. Please try again in a moment."
            )
            return
        if not reply.strip():
            await message.answer("…I got an empty answer. Try rephrasing?")
            return
        memory.add_assistant_message(user_id, reply)
        await message.answer(reply)

    return router

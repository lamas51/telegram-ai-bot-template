from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Deque, Dict, List, Literal


@dataclass(frozen=True)
class Message:
    role: Literal["user", "assistant", "system"]
    content: str


class ConversationMemory:
    """Per-user rolling conversation history kept entirely in process memory.

    Swap this out for a Redis- or DB-backed store before running multi-worker.
    """

    def __init__(self, max_messages: int = 20) -> None:
        if max_messages < 2:
            raise ValueError("max_messages must be >= 2")
        self._max = max_messages
        self._store: Dict[int, Deque[Message]] = defaultdict(lambda: deque(maxlen=max_messages))

    def add_user_message(self, user_id: int, content: str) -> None:
        self._store[user_id].append(Message(role="user", content=content))

    def add_assistant_message(self, user_id: int, content: str) -> None:
        self._store[user_id].append(Message(role="assistant", content=content))

    def get_history(self, user_id: int) -> List[Message]:
        return list(self._store.get(user_id, ()))

    def clear(self, user_id: int) -> None:
        self._store.pop(user_id, None)

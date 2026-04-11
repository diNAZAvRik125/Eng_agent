from __future__ import annotations

from collections import defaultdict, deque


class ConversationMemory:
    def __init__(self, max_messages: int = 6) -> None:
        self._messages: dict[str, deque[str]] = defaultdict(lambda: deque(maxlen=max_messages))

    def add(self, session_id: str, message: str) -> None:
        self._messages[session_id].append(message)

    def last_messages(self, session_id: str) -> list[str]:
        return list(self._messages.get(session_id, ()))

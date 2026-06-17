"""Простой счётчик запросов в памяти (rate limit). ФАЗА 3.

Зачем: не дать одному пользователю/IP сжечь бюджет API. Без внешних
зависимостей — фиксированное окно в 60 секунд на каждый ключ (токен или IP).

Ограничение: счётчик живёт в памяти одного процесса. Для нескольких воркеров/
инстансов нужен общий Redis — это отдельный шаг при масштабировании.
"""
from __future__ import annotations

import threading
import time


class RateLimiter:
    def __init__(self, per_minute: int) -> None:
        self.per_minute = max(0, int(per_minute))
        self._windows: dict[str, tuple[float, int]] = {}  # key -> (начало_окна, счётчик)
        self._lock = threading.Lock()

    def allow(self, key: str, now: float | None = None) -> bool:
        """True, если запрос в пределах лимита. per_minute == 0 -> без лимита."""
        if self.per_minute <= 0:
            return True
        now = now if now is not None else time.monotonic()
        with self._lock:
            window_start, count = self._windows.get(key, (now, 0))
            if now - window_start >= 60.0:
                window_start, count = now, 0  # новое окно
            count += 1
            self._windows[key] = (window_start, count)
            return count <= self.per_minute

    def retry_after(self, key: str, now: float | None = None) -> int:
        """Сколько секунд ждать до сброса окна (для заголовка Retry-After)."""
        now = now if now is not None else time.monotonic()
        with self._lock:
            window_start, _ = self._windows.get(key, (now, 0))
            return max(1, int(60.0 - (now - window_start)))

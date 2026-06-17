"""Нарезка текста на чанки ~N токенов с перекрытием и учётом заголовков.

Зачем перекрытие: чтобы мысль, попавшая на границу двух чанков, не терялась.
Зачем заголовки: мы запоминаем последний Markdown-заголовок (напр. «Расчёт №4»)
как метаданное `section` — это делает ссылку на источник точной и читаемой.

Модуль работает и без tiktoken: если пакет не установлен, число токенов
оценивается грубо (~4 символа на токен). Это нужно, чтобы каркас был запускаем
без установки зависимостей.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .config import get_config

HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")


@dataclass(slots=True)
class Chunk:
    index: int
    text: str
    section: str | None
    token_count: int


def _get_encoder():
    """Вернуть токенизатор tiktoken или None, если пакет недоступен."""
    try:
        import tiktoken
    except Exception:
        return None
    for name in ("cl100k_base", "o200k_base"):
        try:
            return tiktoken.get_encoding(name)
        except Exception:
            continue
    return None


def count_tokens(text: str, enc=None) -> int:
    """Число токенов в тексте (точно через tiktoken, иначе грубая оценка)."""
    if not text:
        return 0
    enc = enc if enc is not None else _get_encoder()
    if enc is None:
        return max(1, len(text) // 4)
    return len(enc.encode(text))


def _tail_by_tokens(text: str, n_tokens: int, enc) -> str:
    """Взять «хвост» текста длиной ~n_tokens токенов (для перекрытия чанков)."""
    if n_tokens <= 0 or not text:
        return ""
    if enc is None:
        return text[-(n_tokens * 4):]
    tokens = enc.encode(text)
    if len(tokens) <= n_tokens:
        return text
    return enc.decode(tokens[-n_tokens:])


def chunk_text(
    text: str,
    *,
    chunk_tokens: int | None = None,
    overlap: int | None = None,
) -> list[Chunk]:
    """Разбить текст на чанки.

    chunk_tokens / overlap по умолчанию берутся из .env (CHUNK_TOKENS,
    CHUNK_OVERLAP). Чанки накапливаются построчно: как только добавление
    следующей строки превысит бюджет токенов — текущий чанк закрывается, а в
    начало следующего переносится «хвост» предыдущего (перекрытие).
    """
    cfg = get_config()
    chunk_tokens = chunk_tokens if chunk_tokens is not None else cfg.chunk_tokens
    overlap = overlap if overlap is not None else cfg.chunk_overlap
    enc = _get_encoder()

    chunks: list[Chunk] = []
    buf: list[str] = []
    buf_tokens = 0
    buf_section: str | None = None
    current_section: str | None = None
    idx = 0

    def flush() -> None:
        nonlocal buf, buf_tokens, buf_section, idx
        body = "\n".join(buf).strip()
        if body:
            chunks.append(
                Chunk(index=idx, text=body, section=buf_section, token_count=count_tokens(body, enc))
            )
            idx += 1
        tail = _tail_by_tokens(body, overlap, enc) if body else ""
        buf = [tail] if tail else []
        buf_tokens = count_tokens(tail, enc) if tail else 0
        buf_section = current_section

    for line in text.splitlines():
        heading = HEADING_RE.match(line.strip())
        if heading:
            current_section = heading.group(2).strip()
        if not buf:
            buf_section = current_section
        line_tokens = count_tokens(line, enc)
        if buf and buf_tokens + line_tokens > chunk_tokens:
            flush()
        buf.append(line)
        buf_tokens += line_tokens

    body = "\n".join(buf).strip()
    if body:
        chunks.append(
            Chunk(index=idx, text=body, section=buf_section, token_count=count_tokens(body, enc))
        )
    return chunks

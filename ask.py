"""Спросить базу знаний из консоли. ФАЗА 2.

Запуск:
    python ask.py "Какая рабочая сетка по сеточной сходимости?"
    python ask.py "..." --fast            # дешёвая/быстрая модель (Haiku)
    python ask.py "..." --top-k 8          # больше фрагментов
    python ask.py "..." --no-answer        # только показать найденные чанки (без Claude)

Нужны: поднятая база (docker compose up -d), проиндексированные документы
(python -m app.ingest) и ключи в .env (OPENAI_API_KEY для поиска,
ANTHROPIC_API_KEY для ответа). С --no-answer ключ Anthropic не нужен.
"""
from __future__ import annotations

import argparse
import sys


def _force_utf8_stdout() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except Exception:
            pass


def main(argv: list[str] | None = None) -> int:
    _force_utf8_stdout()
    parser = argparse.ArgumentParser(description="Вопрос к базе знаний (RAG).")
    parser.add_argument("question", help="вопрос на русском")
    parser.add_argument("--top-k", type=int, default=None, help="сколько фрагментов искать")
    parser.add_argument("--fast", action="store_true", help="дешёвая/быстрая модель (Haiku)")
    parser.add_argument("--no-answer", action="store_true", help="только показать найденные чанки")
    args = parser.parse_args(argv)

    from app.retrieval import search

    chunks = search(args.question, top_k=args.top_k)

    print(f"\nНайдено фрагментов: {len(chunks)}")
    for i, c in enumerate(chunks, 1):
        print(f"  [{i}] score={c.score:.3f}  {c.citation}")

    if args.no_answer:
        print("\n(--no-answer: Claude не вызывался)")
        return 0

    from app.generation import generate_answer

    answer = generate_answer(args.question, chunks, fast=args.fast)
    print("\n=== ОТВЕТ ===")
    print(answer.text)
    if answer.sources:
        print("\n=== ИСТОЧНИКИ ===")
        seen = []
        for c in answer.sources:
            if c.citation not in seen:
                seen.append(c.citation)
        for s in seen:
            print(f"  - {s}")
    if answer.model:
        print(f"\n(модель: {answer.model})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

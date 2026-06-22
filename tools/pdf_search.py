"""Локальный поиск по PDF-мануалам ANSYS — БЕЗ внешней БД и БЕЗ эмбеддингов.

Находит мануалы по части имени и ищет ключевые слова в тексте страниц,
печатает номера страниц и короткие фрагменты. Затем нужные страницы читаются
инструментом Read (PDF, pages="N-M") для подробностей.

Использование:
    python tools/pdf_search.py "<часть имени>" "<ключевые слова>" [--max 10] [--dir "Ansys Manuals"]
    python tools/pdf_search.py --list                # все мануалы
    python tools/pdf_search.py --list fluent         # мануалы со словом 'fluent'

Несколько ключевых слов через пробел = условие AND (страница содержит все).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


def _utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except Exception:
            pass


def find_manuals(folder: Path, name_filter: str | None) -> list[Path]:
    files = sorted(folder.glob("*.pdf"))
    if name_filter:
        nf = name_filter.lower()
        files = [f for f in files if nf in f.name.lower()]
    return files


def search_pdf(path: Path, terms: list[str], max_hits: int) -> list[tuple[int, str]]:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    lowered = [t.lower() for t in terms]
    hits: list[tuple[int, str]] = []
    for i, page in enumerate(reader.pages, 1):
        try:
            text = page.extract_text() or ""
        except Exception:
            continue
        low = text.lower()
        if all(t in low for t in lowered):
            idx = low.find(lowered[0])
            snippet = " ".join(text[max(0, idx - 120): idx + 220].split())
            hits.append((i, snippet))
            if len(hits) >= max_hits:
                break
    return hits


def main(argv: list[str] | None = None) -> int:
    _utf8()
    parser = argparse.ArgumentParser(description="Локальный поиск по PDF-мануалам ANSYS.")
    parser.add_argument("manual", nargs="?", help="часть имени мануала")
    parser.add_argument("query", nargs="?", help="ключевые слова (пробел = AND)")
    parser.add_argument("--dir", default="Ansys Manuals", help="папка с мануалами")
    parser.add_argument("--max", type=int, default=10, help="макс. совпадений на мануал")
    parser.add_argument("--list", dest="do_list", nargs="?", const="", help="показать список мануалов")
    args = parser.parse_args(argv)

    folder = Path(args.dir)
    if not folder.exists():
        print(f"Папка не найдена: {folder}", file=sys.stderr)
        return 2

    if args.do_list is not None:
        for f in find_manuals(folder, args.do_list or None):
            print(f.name)
        return 0

    if not args.manual or not args.query:
        print("Нужно: <часть имени мануала> <ключевые слова>. Либо --list.", file=sys.stderr)
        return 2

    manuals = find_manuals(folder, args.manual)
    if not manuals:
        print(f"Мануалы по '{args.manual}' не найдены. Список: python tools/pdf_search.py --list")
        return 1

    terms = args.query.split()
    for m in manuals:
        print(f"\n=== {m.name} ===")
        try:
            hits = search_pdf(m, terms, args.max)
        except Exception as exc:
            print(f"  ошибка чтения: {exc}")
            continue
        if not hits:
            print("  совпадений не найдено")
        for page, snippet in hits:
            print(f"  стр. {page}: …{snippet}…")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

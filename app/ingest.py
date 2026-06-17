"""Загрузка и индексация документов из ./data в pgvector. ФАЗА 1.

Что делает:
  1) читает файлы из папки данных (PDF, DOCX, TXT, MD);
  2) режет текст на чанки (app/chunking.py);
  3) считает эмбеддинги (app/embeddings.py);
  4) пишет чанки + векторы + метаданные в PostgreSQL (app/db.py).

Запуск:
    python -m app.ingest                  # проиндексировать ./data
    python -m app.ingest --data ./data    # явная папка
    python -m app.ingest --reset          # очистить таблицу и переиндексировать
    python -m app.ingest --dry-run        # только показать, сколько чанков выйдет (без БД)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .chunking import chunk_text
from .config import get_config

SUPPORTED = {".md", ".txt", ".pdf", ".docx"}


def read_text(path: Path) -> str:
    """Прочитать текст из файла по расширению. PDF/DOCX импортируются лениво."""
    suffix = path.suffix.lower()
    if suffix in {".md", ".txt"}:
        return path.read_text(encoding="utf-8", errors="replace")
    if suffix == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("Для PDF нужен пакет pypdf (pip install -r requirements.txt).") from exc
        reader = PdfReader(str(path))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    if suffix == ".docx":
        try:
            import docx  # пакет python-docx
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("Для DOCX нужен пакет python-docx.") from exc
        document = docx.Document(str(path))
        return "\n".join(p.text for p in document.paragraphs)
    raise ValueError(f"Неподдерживаемый формат: {path.suffix}")


def iter_files(data_dir: Path):
    """Перебрать поддерживаемые файлы в папке данных (рекурсивно, по порядку)."""
    for path in sorted(data_dir.rglob("*")):
        if path.is_file() and path.suffix.lower() in SUPPORTED and path.name != ".gitkeep":
            yield path


def ingest_file(conn, path: Path, data_dir: Path) -> int:
    """Проиндексировать один файл: удалить старые чанки и записать новые."""
    from .embeddings import embed_texts

    rel = str(path.relative_to(data_dir)).replace("\\", "/")
    text = read_text(path)
    chunks = chunk_text(text)
    if not chunks:
        return 0
    vectors = embed_texts([c.text for c in chunks])
    with conn.cursor() as cur:
        cur.execute("DELETE FROM doc_chunks WHERE source_file = %s", (rel,))
        for chunk, vec in zip(chunks, vectors):
            cur.execute(
                "INSERT INTO doc_chunks "
                "(source_file, chunk_index, section, content, token_count, embedding) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (rel, chunk.index, chunk.section, chunk.text, chunk.token_count, vec),
            )
    conn.commit()
    return len(chunks)


def dry_run(data_dir: Path) -> None:
    """Показать, сколько чанков выйдет, не трогая БД и не считая эмбеддинги."""
    total_files = total_chunks = 0
    for path in iter_files(data_dir):
        rel = str(path.relative_to(data_dir)).replace("\\", "/")
        chunks = chunk_text(read_text(path))
        total_files += 1
        total_chunks += len(chunks)
        sample = chunks[0].section if chunks else "—"
        print(f"  {rel}: {len(chunks)} чанков (первый раздел: {sample})")
    print(f"[dry-run] Всего: {total_files} файлов, {total_chunks} чанков (БД не использовалась).")


def _force_utf8_stdout() -> None:
    """На Windows консоль часто в cp1251 — принудительно включаем UTF-8 вывод."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except Exception:
            pass


def main(argv: list[str] | None = None) -> int:
    _force_utf8_stdout()
    parser = argparse.ArgumentParser(description="Индексация документов в pgvector.")
    parser.add_argument("--data", help="папка с документами (по умолчанию из .env DATA_DIR)")
    parser.add_argument("--reset", action="store_true", help="очистить таблицу перед индексацией")
    parser.add_argument("--dry-run", action="store_true", help="только посчитать чанки, без БД/эмбеддингов")
    args = parser.parse_args(argv)

    cfg = get_config()
    data_dir = Path(args.data or cfg.data_dir)
    if not data_dir.exists():
        print(f"Папка данных не найдена: {data_dir}", file=sys.stderr)
        return 2

    if args.dry_run:
        dry_run(data_dir)
        return 0

    from . import db

    print(f"Провайдер эмбеддингов: {cfg.embedding_provider} / модель: {cfg.embedding_model}")
    db.ensure_schema()
    total_files = total_chunks = 0
    with db.get_connection() as conn:
        if args.reset:
            with conn.cursor() as cur:
                cur.execute("TRUNCATE doc_chunks RESTART IDENTITY")
            conn.commit()
            print("Таблица doc_chunks очищена (--reset).")
        for path in iter_files(data_dir):
            count = ingest_file(conn, path, data_dir)
            total_files += 1
            total_chunks += count
            print(f"  {path.relative_to(data_dir)}: {count} чанков")

    print(f"Готово: проиндексировано {total_files} файлов, {total_chunks} чанков.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Подключение к PostgreSQL + pgvector и базовые операции со схемой.

Вынесено в отдельный модуль, чтобы ingestion, retrieval и API не дублировали
логику соединения. Тяжёлые импорты (psycopg) делаем ВНУТРИ функций — тогда
каркас можно импортировать ещё до установки зависимостей.
"""
from __future__ import annotations

from contextlib import contextmanager

from .config import get_config


@contextmanager
def get_connection():
    """Открыть соединение с базой по DATABASE_URL и гарантированно закрыть его.

    Использование:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(...)
            conn.commit()
    """
    import psycopg                       # ленивый импорт: нужен только при работе с БД
    from pgvector.psycopg import register_vector

    cfg = get_config()
    conn = psycopg.connect(cfg.require("database_url"))
    try:
        register_vector(conn)            # учим psycopg понимать тип vector
        yield conn
    finally:
        conn.close()


def ensure_schema() -> None:
    """Идемпотентно создать расширение, таблицу и индекс (если их ещё нет).

    Обычно это делает docker-compose через db/init/01_schema.sql при первом
    старте контейнера. Эта функция повторяет то же самое из кода — удобно,
    если база поднята не через compose.
    """
    cfg = get_config()
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
            cur.execute(
                f"""
                CREATE TABLE IF NOT EXISTS doc_chunks (
                    id          BIGSERIAL    PRIMARY KEY,
                    source_file TEXT         NOT NULL,
                    chunk_index INTEGER      NOT NULL,
                    section     TEXT,
                    content     TEXT         NOT NULL,
                    token_count INTEGER,
                    embedding   vector({cfg.embedding_dim}) NOT NULL,
                    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now(),
                    UNIQUE (source_file, chunk_index)
                );
                """
            )
            cur.execute(
                "CREATE INDEX IF NOT EXISTS doc_chunks_embedding_idx "
                "ON doc_chunks USING hnsw (embedding vector_cosine_ops);"
            )
        conn.commit()

"""Поиск по векторной базе. ФАЗА 2.

Вопрос пользователя -> эмбеддинг (app/embeddings.embed_query) -> поиск TOP_K
ближайших чанков по КОСИНУСНОЙ близости в PostgreSQL (оператор pgvector `<=>`).
Возвращаем текст и источники (файл + раздел) для генерации ответа.
"""
from __future__ import annotations

from dataclasses import dataclass

from .config import get_config


@dataclass(slots=True)
class RetrievedChunk:
    """Найденный фрагмент документа вместе с метаданными источника."""
    source_file: str
    chunk_index: int
    section: str | None
    content: str
    score: float  # косинусная близость к вопросу (1.0 = идеально, чем больше — тем лучше)

    @property
    def citation(self) -> str:
        """Человекочитаемая ссылка на источник."""
        return self.source_file + (f" / {self.section}" if self.section else "")


def search(question: str, top_k: int | None = None) -> list[RetrievedChunk]:
    """Найти top_k наиболее близких к вопросу чанков.

    Используем `embedding <=> %s` (косинусное расстояние) для сортировки и
    `1 - (embedding <=> %s)` как оценку близости (score).
    """
    from . import db
    from .embeddings import embed_query

    cfg = get_config()
    top_k = top_k or cfg.retrieval_top_k
    top_k = max(1, min(int(top_k), 20))  # защитный предел против дорогих запросов
    query_vec = embed_query(question)

    sql = (
        "SELECT source_file, chunk_index, section, content, "
        "1 - (embedding <=> %(q)s) AS score "
        "FROM doc_chunks "
        "ORDER BY embedding <=> %(q)s "
        "LIMIT %(k)s"
    )
    results: list[RetrievedChunk] = []
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, {"q": query_vec, "k": top_k})
            for row in cur.fetchall():
                results.append(
                    RetrievedChunk(
                        source_file=row[0],
                        chunk_index=row[1],
                        section=row[2],
                        content=row[3],
                        score=float(row[4]),
                    )
                )
    return results

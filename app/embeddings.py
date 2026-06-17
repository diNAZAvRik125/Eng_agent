"""Обёртка над провайдером эмбеддингов (ЗАМЕНЯЕМАЯ часть).

Эмбеддинг — превращение текста в вектор чисел. По близости векторов ищем
куски документов, похожие на вопрос пользователя.

Провайдер выбирается переменной EMBEDDING_PROVIDER в .env:
  - openai : OpenAI text-embedding-3-small (по умолчанию, как в ТЗ);
  - voyage : Voyage AI (многоязычный, альтернатива);
  - fake   : офлайн-режим без сети/ключей — ДЕТЕРМИНИРОВАННЫЙ псевдо-эмбеддинг.
             Нужен только для тестов и демо: весь пайплайн (ingest → поиск)
             работает без ключей, но КАЧЕСТВО ПОИСКА низкое. В проде не использовать.

Весь остальной код работает только через embed_texts() / embed_query() и не
знает, какой провайдер активен.
"""
from __future__ import annotations

import hashlib
import math

from .config import get_config


class EmbeddingError(RuntimeError):
    """Ошибка получения эмбеддингов (нет ключа, недоступен провайдер и т.п.)."""


# ---------------------------------------------------------------------------
# Провайдеры
# ---------------------------------------------------------------------------

def _fake_embed_one(text: str, dim: int) -> list[float]:
    """Детерминированный псевдо-эмбеддинг для офлайн-тестов (без сети и ключей).

    Идея: раскладываем слова по позициям вектора через хеш. Похожие тексты
    (с общими словами) дают близкие векторы — этого хватает, чтобы проверить
    работу пайплайна и поиска, но НЕ для реального качества.
    """
    vec = [0.0] * dim
    for token in text.lower().split():
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        idx = int.from_bytes(digest[:4], "big") % dim
        val = (int.from_bytes(digest[4:8], "big") % 1000) / 1000.0
        vec[idx] += val
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def _openai_embed(texts: list[str], model: str, dim: int) -> list[list[float]]:
    try:
        from openai import OpenAI
    except ImportError as exc:  # pragma: no cover
        raise EmbeddingError("Не установлен пакет openai (pip install -r requirements.txt).") from exc

    cfg = get_config()
    client = OpenAI(api_key=cfg.require("openai_api_key"))
    kwargs: dict = {"model": model, "input": texts}
    # У моделей text-embedding-3-* можно жёстко задать размерность вектора,
    # чтобы она точно совпадала со схемой БД (vector(1536)).
    if model.startswith("text-embedding-3"):
        kwargs["dimensions"] = dim
    try:
        resp = client.embeddings.create(**kwargs)
    except Exception as exc:  # сетевые/ключевые ошибки
        raise EmbeddingError(f"OpenAI embeddings: {exc}") from exc
    return [item.embedding for item in resp.data]


def _voyage_embed(texts: list[str], model: str, input_type: str) -> list[list[float]]:
    try:
        import voyageai
    except ImportError as exc:  # pragma: no cover
        raise EmbeddingError("Не установлен пакет voyageai.") from exc

    cfg = get_config()
    client = voyageai.Client(api_key=cfg.require("voyage_api_key"))
    try:
        result = client.embed(texts, model=model, input_type=input_type)
    except Exception as exc:
        raise EmbeddingError(f"Voyage embeddings: {exc}") from exc
    return result.embeddings


# ---------------------------------------------------------------------------
# Публичный интерфейс
# ---------------------------------------------------------------------------

def embed_texts(texts: list[str], *, input_type: str = "document") -> list[list[float]]:
    """Вернуть эмбеддинги для списка текстов (батчами).

    input_type: 'document' для индексируемых кусков, 'query' для вопроса
    (важно для Voyage; OpenAI это игнорирует).
    """
    if not texts:
        return []
    cfg = get_config()
    provider = cfg.embedding_provider

    if provider == "fake":
        return [_fake_embed_one(t, cfg.embedding_dim) for t in texts]

    if provider == "openai":
        out: list[list[float]] = []
        batch = 128
        for i in range(0, len(texts), batch):
            out.extend(_openai_embed(texts[i : i + batch], cfg.embedding_model, cfg.embedding_dim))
        return out

    if provider == "voyage":
        out = []
        batch = 64
        for i in range(0, len(texts), batch):
            out.extend(_voyage_embed(texts[i : i + batch], cfg.embedding_model, input_type))
        return out

    raise EmbeddingError(
        f"Неизвестный EMBEDDING_PROVIDER='{provider}'. Допустимо: openai | voyage | fake."
    )


def embed_query(text: str) -> list[float]:
    """Эмбеддинг одного вопроса пользователя (для поиска по базе)."""
    return embed_texts([text], input_type="query")[0]

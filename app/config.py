"""Единая точка конфигурации веб-агента.

Принцип: НИКАКИХ секретов и параметров в коде — всё приходит из переменных
окружения (файл .env). Здесь мы их читаем, по-человечески разбираем и отдаём
остальным модулям в виде одного объекта Config.

Этот модуль безопасно импортировать даже до установки зависимостей:
тяжёлых импортов тут нет, а python-dotenv импортируется «мягко».
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

try:
    from dotenv import load_dotenv
except ImportError:  # пакет ещё не установлен — на этапе каркаса это нормально
    load_dotenv = None


def _as_bool(raw: str, default: bool = False) -> bool:
    """Превратить строку из .env в True/False ('true', '1', 'yes', 'да' -> True)."""
    if not raw:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on", "да"}


def _parse_access_tokens(raw: str) -> dict[str, str]:
    """Разобрать 'ivanov:tok1,petrov:tok2' в словарь {токен: имя_сотрудника}.

    Ключ — токен (его присылает пользователь в запросе), значение — имя
    (его удобно писать в лог «кто что спрашивал»).
    """
    tokens: dict[str, str] = {}
    for pair in raw.split(","):
        pair = pair.strip()
        if not pair or ":" not in pair:
            continue
        name, token = pair.split(":", 1)
        name, token = name.strip(), token.strip()
        if token:
            if token in tokens:
                import warnings

                warnings.warn("ACCESS_TOKENS: повторяющийся токен — запись перезаписана.")
            tokens[token] = name or "unknown"
    return tokens


@dataclass(slots=True)
class Config:
    # Ключи внешних сервисов
    anthropic_api_key: str
    openai_api_key: str
    voyage_api_key: str
    # Модели Claude
    answer_model: str
    fast_model: str
    # Провайдер генерации ответа и модели OpenAI (ваш GPT-аккаунт)
    generation_provider: str
    openai_answer_model: str
    openai_fast_model: str
    # Эмбеддинги
    embedding_provider: str
    embedding_model: str
    embedding_dim: int
    # Векторная база
    database_url: str
    # Нарезка на чанки и поиск
    chunk_tokens: int
    chunk_overlap: int
    retrieval_top_k: int
    # Доступ
    require_auth: bool
    access_tokens: dict[str, str]
    # Защита бюджета
    rate_limit_per_minute: int
    # Данные
    data_dir: str
    # Брендинг (переиспользуем из общего .env)
    company_name: str
    assistant_name: str

    def require(self, attr: str) -> str:
        """Вернуть значение или понятно упасть, если его забыли задать в .env."""
        value = getattr(self, attr, "")
        if not value:
            raise RuntimeError(
                f"В .env не задан обязательный параметр '{attr}'. "
                f"Скопируйте .env.example в .env и заполните его."
            )
        return str(value)


@lru_cache(maxsize=1)
def get_config() -> Config:
    """Загрузить .env один раз и вернуть готовый объект настроек.

    Значения по умолчанию совпадают с .env.example, поэтому каркас можно
    импортировать и без заполненного .env (реальные ключи понадобятся
    только когда модуль действительно обращается к сервису).
    """
    if load_dotenv is not None:
        load_dotenv()  # подхватит .env из корня проекта, если он есть
    g = os.getenv
    return Config(
        anthropic_api_key=g("ANTHROPIC_API_KEY", ""),
        openai_api_key=g("OPENAI_API_KEY", ""),
        voyage_api_key=g("VOYAGE_API_KEY", ""),
        answer_model=g("ANSWER_MODEL", "claude-sonnet-4-6"),
        fast_model=g("FAST_MODEL", "claude-haiku-4-5-20251001"),
        generation_provider=g("GENERATION_PROVIDER", "anthropic").lower(),
        openai_answer_model=g("OPENAI_ANSWER_MODEL", "gpt-4o"),
        openai_fast_model=g("OPENAI_FAST_MODEL", "gpt-4o-mini"),
        embedding_provider=g("EMBEDDING_PROVIDER", "openai").lower(),
        embedding_model=g("EMBEDDING_MODEL", "text-embedding-3-small"),
        embedding_dim=int(g("EMBEDDING_DIM", "1536")),
        database_url=g("DATABASE_URL", ""),
        chunk_tokens=int(g("CHUNK_TOKENS", "800")),
        chunk_overlap=int(g("CHUNK_OVERLAP", "100")),
        retrieval_top_k=int(g("RETRIEVAL_TOP_K", "5")),
        require_auth=_as_bool(g("REQUIRE_AUTH", "true"), default=True),
        access_tokens=_parse_access_tokens(g("ACCESS_TOKENS", "")),
        rate_limit_per_minute=int(g("RATE_LIMIT_PER_MINUTE", "10")),
        data_dir=g("DATA_DIR", "./data"),
        company_name=g("COMPANY_NAME", "Your Company"),
        assistant_name=g("ASSISTANT_NAME", "EngModel Assistant"),
    )

"""Доступ по индивидуальным токенам (безопасный вход). ФАЗА 3.

Схема: у каждого сотрудника свой токен (ACCESS_TOKENS в .env, формат имя:токен).
Токен приходит в заголовке `Authorization: Bearer <token>` (или `X-Access-Token`,
или cookie `access_token`). Здесь мы проверяем его и возвращаем имя сотрудника —
это позволяет вести журнал «кто что спрашивал».

Безопасность:
- сравнение токенов в ПОСТОЯННОЕ время (hmac.compare_digest) — защита от timing-атак;
- сырой токен нигде не логируется;
- проверяем по всем известным токенам, чтобы время ответа не зависело от совпадения.
"""
from __future__ import annotations

import hmac
from typing import Mapping

from .config import get_config


def identify(token: str | None) -> str | None:
    """Вернуть имя сотрудника по токену или None, если токен неизвестен/пуст."""
    if not token or not isinstance(token, str):
        return None
    tokens = get_config().access_tokens  # {токен: имя}
    matched: str | None = None
    for known_token, name in tokens.items():
        # compare_digest — постоянное время; перебираем все, не делая ранний выход
        if hmac.compare_digest(token, known_token):
            matched = name
    return matched


def extract_token(headers: Mapping[str, str], cookies: Mapping[str, str] | None = None) -> str | None:
    """Достать токен из Authorization: Bearer / X-Access-Token / cookie access_token.

    headers — регистронезависимый mapping (как в Starlette/FastAPI Request.headers).
    """
    auth = headers.get("authorization")
    if auth and auth.lower().startswith("bearer "):
        return auth[7:].strip() or None
    xat = headers.get("x-access-token")
    if xat:
        return xat.strip() or None
    if cookies:
        cookie_token = cookies.get("access_token")
        if cookie_token:
            return cookie_token.strip() or None
    return None

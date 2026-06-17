"""FastAPI-приложение: POST /chat + веб-страница чата. ФАЗА 3-4.

Эндпоинты:
  GET  /            — веб-страница чата (web/index.html)
  GET  /health      — проверка живости (без авторизации)
  GET  /api/me      — проверить токен, вернуть имя сотрудника (для UI)
  POST /chat        — вопрос -> ответ + источники (авторизация + rate limit)

Безопасность:
  - доступ по индивидуальным токенам (app/auth), сравнение в постоянное время;
  - rate limit на токен/IP (app/ratelimit); за прокси включайте TRUST_PROXY;
  - security-заголовки, строгий CSP, HSTS, Permissions-Policy;
  - внутренние ошибки наружу не протекают; токены и имена не раскрываются в /chat.

Запуск:
    uvicorn app.api:app --reload     # только локально; в проде без --reload
"""
from __future__ import annotations

import logging
import os
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from . import auth as auth_mod
from .config import get_config
from .ratelimit import RateLimiter

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
LOGGER = logging.getLogger("rag.api")

WEB_DIR = Path(__file__).resolve().parent.parent / "web"

_cfg = get_config()
_limiter = RateLimiter(_cfg.rate_limit_per_minute)

# Громкое предупреждение, если аутентификация выключена (защита от тихого деплоя).
if not _cfg.require_auth:
    LOGGER.warning("REQUIRE_AUTH отключён — /chat доступен БЕЗ токена (публично).")

app = FastAPI(title="Инженерная база знаний (RAG)", docs_url=None, redoc_url=None, openapi_url=None)

# CORS: по умолчанию выключен (тот же домен). '*' запрещён намеренно.
_cors = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip() and o.strip() != "*"]
if _cors:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_cors,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type", "X-Access-Token"],
    )

if WEB_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data:; style-src 'self'; "
        "script-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'"
    )
    return response


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    fast: bool = False

    @field_validator("question")
    @classmethod
    def _strip_and_check(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Вопрос слишком короткий.")
        return value


def get_user(request: Request) -> str:
    """FastAPI-зависимость: проверка токена. Возвращает имя или бросает 401."""
    cfg = get_config()
    token = auth_mod.extract_token(request.headers, request.cookies)
    user = auth_mod.identify(token)
    if cfg.require_auth and not user:
        raise HTTPException(status_code=401, detail="Неверный или отсутствующий токен доступа.")
    return user or "anonymous"


def _client_ip(request: Request) -> str:
    """Реальный IP. X-Forwarded-For читаем ТОЛЬКО при TRUST_PROXY (за доверенным прокси)."""
    if os.getenv("TRUST_PROXY", "").lower() in {"1", "true", "yes"}:
        xff = request.headers.get("x-forwarded-for")
        if xff:
            return xff.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _client_key(request: Request, user: str) -> str:
    if user and user != "anonymous":
        return f"user:{user}"
    return f"ip:{_client_ip(request)}"


@app.exception_handler(Exception)
async def _unhandled(request: Request, exc: Exception):
    # Никогда не отдаём наружу детали/трейс/ключи — только общий текст.
    LOGGER.exception("Unhandled error on %s", request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Внутренняя ошибка сервера."})


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/api/me")
async def me(user: str = Depends(get_user)):
    return {"user": user}


@app.get("/", response_class=HTMLResponse)
async def index():
    index_file = WEB_DIR / "index.html"
    if index_file.exists():
        return HTMLResponse(index_file.read_text(encoding="utf-8"))
    return HTMLResponse("<h1>web/index.html не найден</h1>", status_code=500)


@app.post("/chat")
async def chat(req: ChatRequest, request: Request, user: str = Depends(get_user)):
    key = _client_key(request, user)
    if not _limiter.allow(key):
        raise HTTPException(
            status_code=429,
            detail="Слишком много запросов. Попробуйте через минуту.",
            headers={"Retry-After": str(_limiter.retry_after(key))},
        )
    try:
        from .generation import answer_question

        answer = answer_question(req.question, fast=req.fast)
    except HTTPException:
        raise
    except Exception:
        LOGGER.exception("chat failed for user=%s", user)
        raise HTTPException(status_code=500, detail="Не удалось обработать запрос.")

    LOGGER.info("chat ok user=%s q_len=%d sources=%d", user, len(req.question), len(answer.sources))
    # Имя пользователя НЕ возвращаем (его видно через /api/me) — меньше утечки при краже токена.
    return {
        "answer": answer.text,
        "model": answer.model,
        "sources": [
            {
                "source_file": s.source_file,
                "section": s.section,
                "chunk_index": s.chunk_index,
                "score": round(s.score, 3),
            }
            for s in answer.sources
        ],
    }

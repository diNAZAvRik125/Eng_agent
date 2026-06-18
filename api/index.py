"""Точка входа для Vercel (serverless).

Vercel Python-runtime ищет переменную `app` (ASGI) — реэкспортируем приложение
FastAPI из app/api.py. Всю маршрутизацию (/, /health, /chat, /static, /api/me)
обрабатывает само приложение.
"""
from app.api import app  # noqa: F401

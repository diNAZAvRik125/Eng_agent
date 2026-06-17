"""Тесты безопасности RAG-агента: токены, rate limit и API (реальные кейсы).

Часть тестов (API) требует установленного fastapi — если его нет, они
пропускаются (но логика auth/ratelimit проверяется всегда).
"""
from __future__ import annotations

import os
import unittest

# Готовим окружение ДО первого чтения конфига.
os.environ["ACCESS_TOKENS"] = "ivanov:tok_valid_123,petrov:tok_two"
os.environ["REQUIRE_AUTH"] = "true"
os.environ["EMBEDDING_PROVIDER"] = "fake"
os.environ["RATE_LIMIT_PER_MINUTE"] = "5"

from app.config import get_config  # noqa: E402

get_config.cache_clear()

from app import auth as auth_mod  # noqa: E402
from app.ratelimit import RateLimiter  # noqa: E402


class AuthTests(unittest.TestCase):
    def setUp(self):
        get_config.cache_clear()

    def test_valid_token(self):
        self.assertEqual(auth_mod.identify("tok_valid_123"), "ivanov")
        self.assertEqual(auth_mod.identify("tok_two"), "petrov")

    def test_invalid_tokens(self):
        self.assertIsNone(auth_mod.identify("WRONG"))
        self.assertIsNone(auth_mod.identify(""))
        self.assertIsNone(auth_mod.identify(None))
        self.assertIsNone(auth_mod.identify("tok_valid_123 "))  # с пробелом — уже не тот токен

    def test_extract_token_sources(self):
        self.assertEqual(auth_mod.extract_token({"authorization": "Bearer tok_valid_123"}), "tok_valid_123")
        self.assertEqual(auth_mod.extract_token({"authorization": "bearer tok_two"}), "tok_two")
        self.assertEqual(auth_mod.extract_token({"x-access-token": "tok_two"}), "tok_two")
        self.assertEqual(auth_mod.extract_token({}, {"access_token": "tok_two"}), "tok_two")
        self.assertIsNone(auth_mod.extract_token({}))
        self.assertIsNone(auth_mod.extract_token({"authorization": "Basic xxx"}))


class RateLimitTests(unittest.TestCase):
    def test_limit_and_reset(self):
        rl = RateLimiter(3)
        self.assertEqual([rl.allow("k", now=0) for _ in range(5)], [True, True, True, False, False])
        self.assertTrue(rl.allow("k", now=61))  # окно сбросилось

    def test_zero_is_unlimited(self):
        rl = RateLimiter(0)
        self.assertTrue(all(rl.allow("k", now=0) for _ in range(100)))

    def test_keys_independent(self):
        rl = RateLimiter(1)
        self.assertTrue(rl.allow("a", now=0))
        self.assertFalse(rl.allow("a", now=0))
        self.assertTrue(rl.allow("b", now=0))


try:
    from fastapi.testclient import TestClient

    _HAS_FASTAPI = True
except Exception:
    _HAS_FASTAPI = False


@unittest.skipUnless(_HAS_FASTAPI, "fastapi не установлен — API-тесты пропущены")
class ApiSecurityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        get_config.cache_clear()
        from app import api
        from app import generation
        from app.generation import Answer

        # Подменяем генерацию, чтобы НЕ требовать БД и ключи в тестах.
        def fake_answer_question(question, *, top_k=None, fast=False):
            return Answer(text="ТЕСТОВЫЙ ОТВЕТ", sources=[], model="test-model")

        generation.answer_question = fake_answer_question
        cls.api = api
        cls.client = TestClient(api.app)
        cls.AUTH = {"Authorization": "Bearer tok_valid_123"}

    def test_health_no_auth(self):
        self.assertEqual(self.client.get("/health").status_code, 200)

    def test_chat_requires_token(self):
        r = self.client.post("/chat", json={"question": "нормальный вопрос"})
        self.assertEqual(r.status_code, 401)

    def test_chat_bad_token(self):
        r = self.client.post("/chat", json={"question": "нормальный вопрос"}, headers={"Authorization": "Bearer WRONG"})
        self.assertEqual(r.status_code, 401)

    def test_chat_ok_with_token(self):
        r = self.client.post("/chat", json={"question": "реальный вопрос"}, headers=self.AUTH)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["answer"], "ТЕСТОВЫЙ ОТВЕТ")

    def test_validation_short_question(self):
        r = self.client.post("/chat", json={"question": "a"}, headers=self.AUTH)
        self.assertEqual(r.status_code, 422)

    def test_validation_oversized_question(self):
        r = self.client.post("/chat", json={"question": "x" * 5000}, headers=self.AUTH)
        self.assertEqual(r.status_code, 422)

    def test_security_headers(self):
        h = self.client.get("/health").headers
        self.assertEqual(h.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(h.get("X-Frame-Options"), "DENY")
        self.assertIn("default-src 'self'", h.get("Content-Security-Policy", ""))

    def test_rate_limit_blocks(self):
        self.api._limiter = RateLimiter(3)  # свежий лимит для изоляции
        codes = [
            self.client.post("/chat", json={"question": "вопрос тест"}, headers=self.AUTH).status_code
            for _ in range(5)
        ]
        self.assertEqual(codes.count(200), 3)
        self.assertIn(429, codes)


if __name__ == "__main__":
    unittest.main()

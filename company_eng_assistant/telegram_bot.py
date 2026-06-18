from __future__ import annotations

import json
import logging
import os
import time
import urllib.request
from dataclasses import dataclass

from .agent import AssistantConfig, EngineeringAssistant


LOGGER = logging.getLogger(__name__)
TELEGRAM_LIMIT = 3900


def split_message(text: str, limit: int = TELEGRAM_LIMIT) -> list[str]:
    if len(text) <= limit:
        return [text]
    chunks: list[str] = []
    current: list[str] = []
    current_len = 0
    for paragraph in text.split("\n\n"):
        part = paragraph.strip()
        if not part:
            continue
        projected = current_len + len(part) + (2 if current else 0)
        if projected > limit and current:
            chunks.append("\n\n".join(current))
            current = [part]
            current_len = len(part)
            continue
        if len(part) > limit:
            if current:
                chunks.append("\n\n".join(current))
                current = []
                current_len = 0
            start = 0
            while start < len(part):
                chunks.append(part[start : start + limit])
                start += limit
            continue
        current.append(part)
        current_len = projected
    if current:
        chunks.append("\n\n".join(current))
    return chunks


@dataclass(slots=True)
class TelegramConfig:
    token: str
    poll_timeout: int = 30
    company_name: str = "Your Company"
    assistant_name: str = "EngModel Assistant"


class TelegramBotAPI:
    def __init__(self, token: str) -> None:
        self.base_url = f"https://api.telegram.org/bot{token}"

    def _call(self, method: str, payload: dict) -> dict:
        data = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            url=f"{self.base_url}/{method}",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.loads(response.read().decode("utf-8"))

    def get_updates(self, offset: int | None, timeout: int) -> list[dict]:
        payload = {"timeout": timeout}
        if offset is not None:
            payload["offset"] = offset
        result = self._call("getUpdates", payload)
        return result.get("result", [])

    def send_message(self, chat_id: int, text: str) -> None:
        self._call("sendMessage", {"chat_id": chat_id, "text": text})


class TelegramEngineeringBot:
    def __init__(self, config: TelegramConfig, api: TelegramBotAPI | None = None) -> None:
        self.config = config
        self.api = api or TelegramBotAPI(config.token)
        self.agent = EngineeringAssistant(
            AssistantConfig(company_name=config.company_name, assistant_name=config.assistant_name)
        )

    def build_response_text(self, incoming_text: str, chat_id: int | str) -> str:
        normalized = incoming_text.strip()
        if normalized in {"/start", "/help"}:
            return (
                f"{self.config.assistant_name} готов помогать с постановкой расчетов, моделированием физических процессов, химическими реакциями, выбором подхода в CAE/CFD/Simulink/Python и написанием расчетных скриптов.\n\n"
                "Присылайте текстом задачу, пакет, что не получается и какой результат нужен. Для ответа по загруженной базе знаний используйте `/kb ваш вопрос`. Для поиска по открытым источникам и форумам — `/search ваш запрос`. Если запрос high-stakes, я разделю предварительную инженерную оценку и то, что требует формального согласования."
            )
        if normalized == "/health":
            return f"{self.config.assistant_name}: bot loop is alive."
        if normalized.startswith("/kb"):
            query = normalized[3:].strip()
            if not query:
                return (
                    "Использование: `/kb <вопрос>`.\n\n"
                    "Я отвечу СТРОГО по загруженной базе знаний (RAG) и покажу источники."
                )
            return self._answer_from_kb(query)
        if normalized.startswith("/search") or normalized.startswith("/sources"):
            if normalized in {"/search", "/sources"}:
                return (
                    "Использование: `/search <что нужно найти>`.\n\n"
                    "Я подготовлю целевые ссылки и поисковые формулировки по ANSYS Help, открытым форумам CAD/CAE и профильным источникам."
                )
            return self.agent.respond(normalized, session_id=str(chat_id))
        return self.agent.respond(normalized, session_id=str(chat_id))

    def _answer_from_kb(self, query: str) -> str:
        """Ответ из базы знаний (RAG). Веб-модуль отдельный: при отсутствии
        зависимостей/ключей/базы честно сообщаем, а бот продолжает работать."""
        try:
            from app.generation import answer_question
        except Exception:
            return (
                "База знаний (RAG) недоступна: не установлен веб-модуль. "
                "Это отдельная часть продукта — обратитесь к администратору."
            )
        try:
            answer = answer_question(query)
        except Exception as exc:  # нет ключей/базы/сети
            LOGGER.warning("KB query failed: %s", exc)
            return (
                "Не удалось получить ответ из базы знаний (возможно, не настроены "
                "ключи или база данных). Обратитесь к администратору."
            )
        lines = [answer.text]
        if answer.sources:
            seen: list[str] = []
            for s in answer.sources:
                if s.citation not in seen:
                    seen.append(s.citation)
            lines.append("\nИсточники:")
            lines.extend(f"- {c}" for c in seen)
        return "\n".join(lines)

    def handle_update(self, update: dict) -> None:
        message = update.get("message") or {}
        chat = message.get("chat") or {}
        chat_id = chat.get("id")
        text = message.get("text")
        if chat_id is None or not text:
            return
        response = self.build_response_text(text, chat_id)
        for chunk in split_message(response):
            self.api.send_message(chat_id, chunk)

    def run_forever(self) -> None:
        offset: int | None = None
        LOGGER.info("Starting Telegram poller")
        while True:
            try:
                updates = self.api.get_updates(offset=offset, timeout=self.config.poll_timeout)
                for update in updates:
                    offset = update["update_id"] + 1
                    self.handle_update(update)
            except Exception as exc:  # pragma: no cover
                LOGGER.exception("Polling error: %s", exc)
                time.sleep(3)


def config_from_env() -> TelegramConfig:
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    return TelegramConfig(
        token=token,
        poll_timeout=int(os.getenv("TELEGRAM_POLL_TIMEOUT", "30")),
        company_name=os.getenv("COMPANY_NAME", "Your Company"),
        assistant_name=os.getenv("ASSISTANT_NAME", "EngModel Assistant"),
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    config = config_from_env()
    bot = TelegramEngineeringBot(config)
    bot.run_forever()


if __name__ == "__main__":
    main()

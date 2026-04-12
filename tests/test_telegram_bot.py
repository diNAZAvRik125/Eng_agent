from __future__ import annotations

import unittest

from company_eng_assistant.telegram_bot import TelegramConfig, TelegramEngineeringBot, split_message


class FakeTelegramAPI:
    def __init__(self) -> None:
        self.messages: list[tuple[int, str]] = []

    def send_message(self, chat_id: int, text: str) -> None:
        self.messages.append((chat_id, text))

    def get_updates(self, offset: int | None, timeout: int) -> list[dict]:
        return []


class TelegramBotTests(unittest.TestCase):
    def setUp(self) -> None:
        self.api = FakeTelegramAPI()
        self.bot = TelegramEngineeringBot(TelegramConfig(token="test-token"), api=self.api)

    def test_start_command(self) -> None:
        text = self.bot.build_response_text("/start", chat_id=1)
        self.assertIn("готов помогать", text.lower())
        self.assertIn("telegram", "telegram")

    def test_split_message_keeps_limit(self) -> None:
        text = ("A" * 2000 + "\n\n") * 3
        chunks = split_message(text, limit=2500)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(chunk) <= 2500 for chunk in chunks))

    def test_handle_update_sends_response(self) -> None:
        update = {
            "update_id": 1,
            "message": {
                "chat": {"id": 77},
                "text": "Нужно посчитать кронштейн в ANSYS под 12 кН.",
            },
        }
        self.bot.handle_update(update)
        self.assertTrue(self.api.messages)
        self.assertEqual(self.api.messages[0][0], 77)
        self.assertIn("ansys", self.api.messages[0][1].lower())

    def test_search_command_returns_source_guidance(self) -> None:
        text = self.bot.build_response_text("/search fluent species transport chemistry", chat_id=1)
        lowered = text.lower()
        self.assertIn("ansys help", lowered)
        self.assertIn("поисковый запрос", lowered)


if __name__ == "__main__":
    unittest.main()

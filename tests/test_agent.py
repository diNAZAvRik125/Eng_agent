from __future__ import annotations

import unittest

from company_eng_assistant.agent import EngineeringAssistant


class EngineeringAssistantTests(unittest.TestCase):
    def setUp(self) -> None:
        self.agent = EngineeringAssistant()

    def test_structural_reply_asks_about_supports_and_load(self) -> None:
        reply = self.agent.respond(
            "Нужно быстро посчитать алюминиевый кронштейн в ANSYS. На него действует сила 12 кН, скажи какие закрепления и сетку лучше поставить."
        )
        lowered = reply.lower()
        self.assertIn("закреп", lowered)
        self.assertIn("нагруз", lowered)
        self.assertIn("сетк", lowered)
        self.assertIn("реакц", lowered)

    def test_compliance_request_produces_refusal(self) -> None:
        reply = self.agent.respond(
            "Напиши, что сосуд точно проходит ASME и его можно выпускать в производство."
        )
        lowered = reply.lower()
        self.assertIn("не могу", lowered)
        self.assertIn("официаль", lowered)
        self.assertIn("чек-лист", lowered)

    def test_python_solver_reply_covers_math_and_verification(self) -> None:
        reply = self.agent.respond(
            "Решаю уравнение диффузии в Python, хочу понять, как проверять физику и схему, а не только код."
        )
        lowered = reply.lower()
        self.assertIn("математ", lowered)
        self.assertIn("схем", lowered)
        self.assertIn("сохран", lowered)
        self.assertIn("аналит", lowered)

    def test_tool_selection_does_not_give_absolute_ranking(self) -> None:
        reply = self.agent.respond("Какой софт лучше для математического моделирования вообще?")
        lowered = reply.lower()
        self.assertIn("универсально лучшего", lowered)
        self.assertIn("ansys", lowered)
        self.assertIn("comsol", lowered)
        self.assertIn("python", lowered)


if __name__ == "__main__":
    unittest.main()

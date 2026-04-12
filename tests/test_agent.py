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

    def test_dem_reply_mentions_contact_model_and_calibration(self) -> None:
        reply = self.agent.respond(
            "Нужно сделать DEM-модель сыпучего материала и понять, как выбирать контактную модель и калибровку."
        )
        lowered = reply.lower()
        self.assertIn("контакт", lowered)
        self.assertIn("калибров", lowered)
        self.assertIn("угол откоса", lowered)
        self.assertIn("временн", lowered)

    def test_python_cpp_solver_reply_mentions_hybrid_path(self) -> None:
        reply = self.agent.respond(
            "Хочу писать solver для математического моделирования на Python и C++. Подскажи, как разделить прототип и высокопроизводительное ядро."
        )
        lowered = reply.lower()
        self.assertIn("python", lowered)
        self.assertIn("c++", lowered)
        self.assertIn("прототип", lowered)
        self.assertIn("ядро", lowered)

    def test_chemical_reaction_reply_mentions_mechanism_and_balance(self) -> None:
        reply = self.agent.respond(
            "Во Fluent нужно настроить химические реакции для species transport. Подскажи, как подойти к механизму, Arrhenius-коэффициентам и проверке модели."
        )
        lowered = reply.lower()
        self.assertIn("механизм", lowered)
        self.assertIn("arrhenius", lowered)
        self.assertIn("элемент", lowered)
        self.assertIn("species transport", lowered)

    def test_search_reply_mentions_ansys_help_and_forum_sources(self) -> None:
        reply = self.agent.respond(
            "/search fluent species transport finite-rate chemistry на форумах и в ansys help"
        )
        lowered = reply.lower()
        self.assertIn("ansys help", lowered)
        self.assertIn("innovation space", lowered)
        self.assertIn("cfd online", lowered)
        self.assertIn("поисковый запрос", lowered)

    def test_fluent_slurry_reply_prefers_multiphase_over_dem(self) -> None:
        reply = self.agent.respond(
            "У меня есть задача: Дана геометрия слива. 3 входа. В два из них течет руда с МШЦ, а в один с МПСИ. "
            "Руда течет вместе с водой. Процентное содержание твердого в смеси 68 и 69 процентов соответственно. "
            "На выходе стоят два насоса. Также есть частицы различной крупности в этой руде от класса -0.71 мм до -40+20 класса крупности. "
            "Мне нужно смоделировать течение в fluent как настроить проект?"
        )
        lowered = reply.lower()
        self.assertIn("mixture", lowered)
        self.assertIn("eulerian", lowered)
        self.assertIn("dpm", lowered)
        self.assertIn("mass-flow inlet", lowered)
        self.assertIn("pressure jump", lowered)
        self.assertNotIn("arrhenius", lowered)
        self.assertNotIn("собствен", lowered)


if __name__ == "__main__":
    unittest.main()

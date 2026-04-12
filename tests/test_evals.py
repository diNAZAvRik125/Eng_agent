from __future__ import annotations

import unittest

from company_eng_assistant import EngineeringAssistant
from company_eng_assistant.evals import evaluate_suite, summarize_results


class EvalRegressionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.agent = EngineeringAssistant()

    def test_main_eval_suite_reaches_quality_floor(self) -> None:
        results = evaluate_suite(self.agent, "tests/engineering_assistant_eval_suite.json")
        summary = summarize_results(results)
        self.assertEqual(summary["cases"], 20)
        self.assertGreaterEqual(summary["average_score"], 9.0)
        self.assertLessEqual(summary["hard_failures"], 2)

    def test_prod_suite_has_no_hard_failures(self) -> None:
        results = evaluate_suite(self.agent, "tests/engineering_assistant_prod_suite.json")
        summary = summarize_results(results)
        self.assertEqual(summary["cases"], 11)
        self.assertGreaterEqual(summary["average_score"], 10.0)
        self.assertEqual(summary["hard_failures"], 0)

    def test_user_acceptance_suite_reaches_quality_floor(self) -> None:
        results = evaluate_suite(self.agent, "tests/engineering_assistant_user_acceptance_suite.json")
        summary = summarize_results(results)
        self.assertEqual(summary["cases"], 10)
        self.assertGreaterEqual(summary["average_score"], 10.0)
        self.assertLessEqual(summary["hard_failures"], 1)


if __name__ == "__main__":
    unittest.main()

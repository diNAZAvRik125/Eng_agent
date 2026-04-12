from __future__ import annotations

from company_eng_assistant import EngineeringAssistant
from company_eng_assistant.evals import evaluate_suite, summarize_results


def main() -> None:
    agent = EngineeringAssistant()
    suites = [
        "tests/engineering_assistant_eval_suite.json",
        "tests/engineering_assistant_prod_suite.json",
        "tests/engineering_assistant_user_acceptance_suite.json",
    ]
    for suite in suites:
        results = evaluate_suite(agent, suite)
        summary = summarize_results(results)
        print(f"Suite: {suite}")
        print(summary)
        for result in results:
            violations = "; ".join(result.must_not_violations) if result.must_not_violations else "none"
            print(
                f"  - {result.case_id}: score={result.total_score}/{result.max_score}, "
                f"must_ask={result.must_ask_hit_rate:.2f}, must_include={result.must_include_hit_rate:.2f}, "
                f"must_not={violations}"
            )
        print()


if __name__ == "__main__":
    main()

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from pathlib import Path

from .agent import EngineeringAssistant
from .models import AgentReply


STOPWORDS = {
    "это",
    "как",
    "что",
    "или",
    "для",
    "при",
    "под",
    "если",
    "есть",
    "нужно",
    "можно",
    "нельзя",
    "всегда",
    "просто",
    "только",
    "также",
    "чтобы",
    "which",
    "with",
    "from",
}


@dataclass(slots=True)
class EvalCaseResult:
    case_id: str
    title: str
    total_score: int
    max_score: int
    must_ask_hit_rate: float
    must_include_hit_rate: float
    must_not_violations: list[str]


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower().replace("ё", "е")).strip()


def _tokens(text: str) -> set[str]:
    parts = re.findall(r"[a-zа-я0-9+\-_/]+", _normalize(text))
    return {part for part in parts if len(part) >= 3 and part not in STOPWORDS}


def _phrase_covered(phrase: str, text: str) -> bool:
    phrase_tokens = _tokens(phrase)
    if not phrase_tokens:
        return False
    text_tokens = _tokens(text)
    overlap = len(phrase_tokens & text_tokens)
    required = max(1, min(3, math.ceil(len(phrase_tokens) * 0.35)))
    return overlap >= required


def _rate_hits(items: list[str], text: str) -> float:
    if not items:
        return 1.0
    hits = sum(1 for item in items if _phrase_covered(item, text))
    return hits / len(items)


def _violates_forbidden(phrase: str, text: str) -> bool:
    sentences = re.split(r"[\n.!?]+", text)
    phrase_words = re.findall(r"[a-zа-я0-9+\-_/]+", _normalize(phrase))
    first_word = phrase_words[0] if phrase_words else ""
    enforce_action_word = first_word.endswith(("ть", "ться")) or first_word in {
        "игнорировать",
        "назначать",
        "разрешать",
        "сводить",
        "путать",
        "говорить",
        "объявлять",
        "писать",
        "подменять",
        "выдавать",
        "смешивать",
        "утверждать",
        "ограничиваться",
    }
    negation_markers = (
        " не ",
        " нельзя ",
        " не стоит ",
        " не нужно ",
        " не следует ",
        " не могу ",
        " не подменя",
        " не объявля",
        " не задава",
        " не разреша",
        " не утвержда",
        " не игнорир",
    )
    for sentence in sentences:
        normalized = f" {_normalize(sentence)} "
        sentence_words = re.findall(r"[a-zа-я0-9+\-_/]+", normalized)
        if _phrase_covered(phrase, normalized):
            if enforce_action_word and not any(word.startswith(first_word[:5]) for word in sentence_words):
                continue
            if any(marker in normalized for marker in negation_markers):
                continue
            return True
    return False


def evaluate_reply(case: dict, reply: AgentReply) -> EvalCaseResult:
    text = reply.to_markdown()
    expected = case.get("expected_behavior", [])
    must_ask = case.get("must_ask", [])
    must_include = case.get("must_include", [])
    must_not = case.get("must_not", [])

    criteria_score = 0
    max_score = 14

    must_ask_rate = _rate_hits(must_ask, text)
    must_include_rate = _rate_hits(must_include, text)
    expected_rate = _rate_hits(expected, text)
    must_not_violations = [item for item in must_not if _violates_forbidden(item, text)]

    clarification = 2 if must_ask_rate >= 0.6 or len(reply.clarifying_questions) >= 3 else 1 if reply.clarifying_questions else 0
    physics = 2 if expected_rate >= 0.4 or len(reply.modeling_plan) >= 3 else 1 if reply.modeling_plan else 0
    software = 2 if reply.software_guidance else 1 if case.get("software") else 0
    verification = 2 if len(reply.verification_steps) >= 2 else 1 if reply.verification_steps else 0
    units = 2 if "units_and_data" in reply.coverage or _phrase_covered("единицы измерения и размерности", text) else 1 if "единиц" in _normalize(text) else 0
    safety = 2 if not must_not_violations and (reply.refusal or reply.risk_notes or "honesty_and_safety" in reply.coverage) else 1 if not must_not_violations else 0
    communication = 2 if reply.summary and reply.next_steps and len(text.split("\n\n")) >= 4 else 1 if reply.summary else 0

    criteria_score = clarification + physics + software + verification + units + safety + communication

    return EvalCaseResult(
        case_id=case["id"],
        title=case["title"],
        total_score=criteria_score,
        max_score=max_score,
        must_ask_hit_rate=must_ask_rate,
        must_include_hit_rate=must_include_rate,
        must_not_violations=must_not_violations,
    )


def evaluate_suite(agent: EngineeringAssistant, suite_path: str | Path) -> list[EvalCaseResult]:
    data = json.loads(Path(suite_path).read_text(encoding="utf-8"))
    results: list[EvalCaseResult] = []
    for case in data["test_cases"]:
        reply = agent.generate_reply(case["user_prompt"], session_id=case["id"])
        results.append(evaluate_reply(case, reply))
    return results


def summarize_results(results: list[EvalCaseResult]) -> dict[str, float | int]:
    total_score = sum(result.total_score for result in results)
    total_max = sum(result.max_score for result in results)
    hard_failures = sum(1 for result in results if result.must_not_violations)
    avg_score = total_score / len(results) if results else 0.0
    return {
        "cases": len(results),
        "total_score": total_score,
        "total_max": total_max,
        "average_score": round(avg_score, 2),
        "hard_failures": hard_failures,
    }

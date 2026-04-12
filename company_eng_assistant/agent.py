from __future__ import annotations

from dataclasses import dataclass

from .knowledge import DOMAIN_PLAYBOOKS, SCENARIO_CARDS, SOFTWARE_GUIDANCE
from .memory import ConversationMemory
from .models import AgentReply, RequestAnalysis
from .router import build_analysis
from .source_search import build_search_guidance


def _unique(items: list[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            ordered.append(item)
    return ordered


@dataclass(slots=True)
class AssistantConfig:
    company_name: str = "Your Company"
    assistant_name: str = "EngModel Assistant"


class EngineeringAssistant:
    def __init__(self, config: AssistantConfig | None = None) -> None:
        self.config = config or AssistantConfig()
        self.memory = ConversationMemory()

    def analyze(self, text: str, session_id: str | None = None) -> RequestAnalysis:
        analysis = build_analysis(text)
        if session_id:
            history = " ".join(self.memory.last_messages(session_id))
            if history and analysis.domains == ["general"]:
                historical = build_analysis(history)
                if historical.domains != ["general"]:
                    analysis.domains = historical.domains
                if not analysis.software and historical.software:
                    analysis.software = historical.software
        return analysis

    def generate_reply(self, text: str, session_id: str | None = None) -> AgentReply:
        if session_id:
            self.memory.add(session_id, text)
        analysis = self.analyze(text, session_id=session_id)

        clarifying_questions: list[str] = []
        modeling_plan: list[str] = []
        software_guidance: list[str] = []
        search_guidance: list[str] = []
        verification_steps: list[str] = []
        coding_support: list[str] = []
        risk_notes: list[str] = []
        coverage: set[str] = set()
        refusal: str | None = None

        summary = self._compose_summary(analysis)

        for domain_key in analysis.domains:
            playbook = DOMAIN_PLAYBOOKS[domain_key]
            clarifying_questions.extend(playbook.clarifying_questions)
            modeling_plan.extend(playbook.modeling_plan)
            verification_steps.extend(playbook.verification_steps)
            coding_support.extend(playbook.coding_support)

        for software in analysis.software:
            software_guidance.extend(SOFTWARE_GUIDANCE.get(software, ()))

        if analysis.asks_for_search or "chemical_reactions" in analysis.domains:
            search_guidance.extend(build_search_guidance(analysis))

        for scenario_key in analysis.scenarios:
            scenario = SCENARIO_CARDS[scenario_key]
            clarifying_questions.extend(scenario.clarifying_questions)
            modeling_plan.extend(scenario.modeling_plan)
            software_guidance.extend(scenario.software_guidance)
            verification_steps.extend(scenario.verification_steps)
            coding_support.extend(scenario.coding_support)
            risk_notes.extend(scenario.risk_notes)
            if scenario.summary_override:
                summary = scenario.summary_override
            if scenario.refusal:
                refusal = scenario.refusal

        if analysis.mentions_units:
            coverage.add("units_and_data")
        if clarifying_questions:
            coverage.add("clarification")
        if modeling_plan:
            coverage.add("physics")
        if software_guidance:
            coverage.add("software_practicality")
        if search_guidance:
            coverage.add("references")
        if verification_steps:
            coverage.add("verification")
        if refusal or risk_notes:
            coverage.add("honesty_and_safety")

        return AgentReply(
            summary=summary,
            clarifying_questions=_unique(clarifying_questions)[:6],
            modeling_plan=_unique(modeling_plan)[:8],
            software_guidance=_unique(software_guidance)[:6],
            search_guidance=_unique(search_guidance)[:6],
            verification_steps=_unique(verification_steps)[:6],
            coding_support=_unique(coding_support)[:5] if analysis.asks_for_code or analysis.asks_for_automation else _unique(coding_support)[:2],
            risk_notes=_unique(risk_notes)[:5],
            next_steps=self._next_steps(analysis),
            coverage=coverage,
            refusal=refusal,
        )

    def respond(self, text: str, session_id: str | None = None) -> str:
        return self.generate_reply(text, session_id=session_id).to_markdown()

    def _compose_summary(self, analysis: RequestAnalysis) -> str:
        if analysis.asks_for_certification:
            return "По этому запросу сначала нужно отделить инженерную предварительную оценку от официального нормативного заключения."
        if analysis.asks_for_search:
            return "Собираю маршрут поиска так, чтобы сначала смотреть официальный источник по модели, а затем открытые CAD/CAE-форумы и практические обсуждения."
        if analysis.asks_for_software_choice:
            return "Я бы не выбирал пакет по общему рейтингу: сначала зафиксировал бы класс задач, требования к физике, кастомизации и автоматизации."
        primary = DOMAIN_PLAYBOOKS[analysis.domains[0]]
        if analysis.software:
            return f"Запрос выглядит как {primary.key} задача в {', '.join(analysis.software)}. Сначала уточняем постановку, затем предлагаем рабочий инженерный план и проверки."
        return primary.summary

    def _next_steps(self, analysis: RequestAnalysis) -> list[str]:
        steps: list[str] = []
        if analysis.asks_for_software_choice:
            steps.append("Напишите 2-3 типовых задачи вашей команды, и я соберу shortlist по пакетам с плюсами, минусами и рисками внедрения.")
        elif analysis.asks_for_automation or analysis.asks_for_code:
            steps.append("Если хотите, следующим сообщением я могу выдать шаблон структуры расчетного проекта и стартовый код на Python, C++ или в гибридной схеме Python + C++.")
        elif analysis.asks_for_search:
            steps.append("Если хотите, следующим сообщением я могу сузить поиск под конкретный пакет и собрать короткий запрос только по ANSYS Help, форумам CAD/CAE или OpenFOAM-источникам.")
        else:
            steps.append("Если пришлете геометрию задачи, граничные условия и целевую метрику, я разложу постановку уже без общих мест.")
        if analysis.asks_for_debugging:
            steps.append("Если есть лог солвера или скрин ключевых настроек, можно пройти по диагностике точечно.")
        if analysis.asks_for_certification:
            steps.append("Я могу помочь составить чек-лист нормативной проверки и перечень недостающих данных для внутреннего review.")
        return steps

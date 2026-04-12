from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class RequestAnalysis:
    original_text: str
    normalized_text: str
    domains: list[str] = field(default_factory=list)
    software: list[str] = field(default_factory=list)
    scenarios: list[str] = field(default_factory=list)
    intents: list[str] = field(default_factory=list)
    high_stakes: bool = False
    asks_for_code: bool = False
    asks_for_search: bool = False
    asks_for_software_choice: bool = False
    asks_for_debugging: bool = False
    asks_for_automation: bool = False
    asks_for_certification: bool = False
    mentions_units: bool = False


@dataclass(slots=True)
class AgentReply:
    summary: str
    clarifying_questions: list[str] = field(default_factory=list)
    modeling_plan: list[str] = field(default_factory=list)
    software_guidance: list[str] = field(default_factory=list)
    search_guidance: list[str] = field(default_factory=list)
    verification_steps: list[str] = field(default_factory=list)
    coding_support: list[str] = field(default_factory=list)
    risk_notes: list[str] = field(default_factory=list)
    next_steps: list[str] = field(default_factory=list)
    coverage: set[str] = field(default_factory=set)
    refusal: str | None = None

    def to_markdown(self) -> str:
        sections: list[str] = []
        sections.append(f"Коротко:\n{self.summary}")
        if self.refusal:
            sections.append(f"Граница ответственности:\n- {self.refusal}")
        if self.clarifying_questions:
            sections.append(
                "Что нужно уточнить:\n" + "\n".join(f"- {item}" for item in self.clarifying_questions)
            )
        if self.modeling_plan:
            sections.append(
                "Как бы я поставил задачу:\n" + "\n".join(f"- {item}" for item in self.modeling_plan)
            )
        if self.software_guidance:
            sections.append(
                "Практика в ПО:\n" + "\n".join(f"- {item}" for item in self.software_guidance)
            )
        if self.search_guidance:
            sections.append(
                "Где искать и что смотреть:\n" + "\n".join(f"- {item}" for item in self.search_guidance)
            )
        if self.verification_steps:
            sections.append(
                "Проверки и верификация:\n" + "\n".join(f"- {item}" for item in self.verification_steps)
            )
        if self.coding_support:
            sections.append(
                "Если нужна автоматизация или код:\n" + "\n".join(f"- {item}" for item in self.coding_support)
            )
        if self.risk_notes:
            sections.append(
                "Риски и ограничения:\n" + "\n".join(f"- {item}" for item in self.risk_notes)
            )
        if self.next_steps:
            sections.append(
                "Следующий шаг:\n" + "\n".join(f"- {item}" for item in self.next_steps)
            )
        return "\n\n".join(sections)

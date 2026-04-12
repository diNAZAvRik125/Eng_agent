from __future__ import annotations

import re

from .knowledge import DOMAIN_PLAYBOOKS, SCENARIO_CARDS
from .models import RequestAnalysis


SOFTWARE_PATTERNS: dict[str, tuple[str, ...]] = {
    "ANSYS Mechanical": ("ansys mechanical", "mechanical"),
    "ANSYS": ("ansys",),
    "Abaqus/CAE": ("abaqus",),
    "COMSOL Multiphysics": ("comsol",),
    "ANSYS Fluent": ("fluent",),
    "Ansys Chemkin": ("chemkin", "ansys chemkin"),
    "ЛОГОС": ("логос", "logos"),
    "CADFlo": ("cadflo", "cad flo"),
    "КОМПАС-3D": ("компас", "kompas-3d", "kompas3d", "компас-3d"),
    "T-FLEX CAD": ("t-flex", "t flex", "т-flex", "т флекс", "tflex"),
    "CAE Fidesys": ("fidesys", "cae fidesys", "фидесис"),
    "OpenFOAM": ("openfoam",),
    "blueCFD-Core": ("bluecfd", "bluecfd-core", "bluecfd core"),
    "MATLAB": ("matlab",),
    "Simulink": ("simulink",),
    "Python": ("python", "numpy", "scipy", "fenics"),
    "C++": ("c++", "cpp", "cxx", "с++"),
    "PLAXIS": ("plaxis",),
    "PV Elite": ("pv elite",),
}


def normalize_text(text: str) -> str:
    lowered = text.lower().replace("ё", "е")
    lowered = re.sub(r"\s+", " ", lowered)
    return lowered.strip()


def detect_software(text: str) -> list[str]:
    found: list[str] = []
    normalized = normalize_text(text)
    for software, patterns in SOFTWARE_PATTERNS.items():
        if any(pattern in normalized for pattern in patterns):
            found.append(software)
    return found


def detect_domains(text: str) -> list[str]:
    normalized = normalize_text(text)
    scores: list[tuple[int, str]] = []
    for key, playbook in DOMAIN_PLAYBOOKS.items():
        score = sum(1 for keyword in playbook.keywords if keyword in normalized)
        if score > 0:
            scores.append((score, key))
    scores.sort(reverse=True)
    if not scores:
        return ["general"]
    top_score = scores[0][0]
    return [key for score, key in scores if score == top_score][:2]


def detect_scenarios(text: str) -> list[str]:
    normalized = normalize_text(text)
    matched: list[str] = []
    for key, scenario in SCENARIO_CARDS.items():
        if any(keyword in normalized for keyword in scenario.trigger_keywords):
            matched.append(key)
    return matched


def build_analysis(text: str) -> RequestAnalysis:
    normalized = normalize_text(text)
    asks_for_code = any(
        token in normalized
        for token in ("python", "c++", "cpp", "с++", "скрипт", "код", "программа", "автоматиз", "solver", "солвер")
    )
    asks_for_search = any(
        token in normalized
        for token in (
            "/search",
            "/sources",
            "найди",
            "поищи",
            "поиск",
            "форум",
            "форумы",
            "справк",
            "документац",
            "innovation space",
            "cfd-online",
            "grabcad",
        )
    )
    asks_for_software_choice = "какой софт" in normalized or "что лучше" in normalized
    asks_for_debugging = any(token in normalized for token in ("ошиб", "скачк", "не сход", "сломана", "debug", "неустойчив"))
    asks_for_automation = any(token in normalized for token in ("автоматиз", "200 вариант", "серии расчетов", "batch", "пайплайн"))
    asks_for_certification = any(token in normalized for token in ("asme", "сертифик", "выпускать", "соответствует"))
    mentions_units = bool(re.search(r"\b(кн|н|мм|мпа|гпа|вт|вт/м2к|гц|с)\b", normalized))

    intents: list[str] = []
    if asks_for_code:
        intents.append("coding")
    if asks_for_search:
        intents.append("search")
    if asks_for_software_choice:
        intents.append("tool_selection")
    if asks_for_debugging:
        intents.append("debugging")
    if asks_for_automation:
        intents.append("automation")
    if asks_for_certification:
        intents.append("compliance")

    return RequestAnalysis(
        original_text=text,
        normalized_text=normalized,
        domains=detect_domains(normalized),
        software=detect_software(normalized),
        scenarios=detect_scenarios(normalized),
        intents=intents,
        high_stakes=asks_for_certification,
        asks_for_code=asks_for_code,
        asks_for_search=asks_for_search,
        asks_for_software_choice=asks_for_software_choice,
        asks_for_debugging=asks_for_debugging,
        asks_for_automation=asks_for_automation,
        asks_for_certification=asks_for_certification,
        mentions_units=mentions_units,
    )

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import quote_plus

from .models import RequestAnalysis


STOPWORDS = {
    "ansys",
    "cfd",
    "cad",
    "cae",
    "как",
    "что",
    "где",
    "или",
    "для",
    "при",
    "надо",
    "нужно",
    "можно",
    "хочу",
    "нужен",
    "нужна",
    "нужны",
    "помоги",
    "подскажи",
    "найди",
    "поищи",
    "поиск",
    "поиска",
    "поиском",
    "форум",
    "форумы",
    "справка",
    "справки",
    "источник",
    "источники",
    "документация",
    "документации",
}


@dataclass(frozen=True, slots=True)
class SearchSource:
    key: str
    label: str
    description: str
    landing_url: str
    sites: tuple[str, ...]
    domains: tuple[str, ...] = ()
    software: tuple[str, ...] = ()
    query_hints: tuple[str, ...] = ()


SOURCE_CATALOG: tuple[SearchSource, ...] = (
    SearchSource(
        key="ansys_help",
        label="ANSYS Help",
        description="Официальная справка по Fluent, Mechanical и связанной физике; это первый источник по настройке моделей и терминологии.",
        landing_url="https://ansyshelp.ansys.com",
        sites=("ansyshelp.ansys.com",),
        domains=("structural", "cfd", "thermal", "chemical_reactions"),
        software=("ANSYS Mechanical", "ANSYS Fluent", "Ansys Chemkin"),
        query_hints=("species transport", "finite-rate chemistry", "surface reactions"),
    ),
    SearchSource(
        key="ansys_forum",
        label="ANSYS Innovation Space",
        description="Открытые знания и обсуждения по постановке задач в продуктах ANSYS, включая Fluent и химические модели.",
        landing_url="https://innovationspace.ansys.com/knowledge/forums/",
        sites=("innovationspace.ansys.com",),
        domains=("cfd", "thermal", "chemical_reactions"),
        software=("ANSYS Fluent", "Ansys Chemkin"),
        query_hints=("forum fluent", "species transport", "reactions"),
    ),
    SearchSource(
        key="chemkin",
        label="Ansys Chemkin",
        description="Официальная продуктовая точка для детальной кинетики, CHEMKIN-механизмов и табличной подготовки химии.",
        landing_url="https://www.ansys.com/products/fluids/ansys-chemkin",
        sites=("ansys.com",),
        domains=("chemical_reactions",),
        software=("Ansys Chemkin", "ANSYS Fluent"),
        query_hints=("chemkin", "reaction mechanism", "kinetics"),
    ),
    SearchSource(
        key="openfoam_docs",
        label="OpenFOAM Docs",
        description="Официальная документация OpenFOAM по reactingFoam, chemistryProperties и combustionProperties.",
        landing_url="https://doc.openfoam.com/2306/tools/processing/solvers/rtm/combustion/reactingFoam/",
        sites=("doc.openfoam.com", "openfoam.org"),
        domains=("cfd", "chemical_reactions"),
        software=("OpenFOAM", "blueCFD-Core"),
        query_hints=("reactingFoam", "chemistryProperties", "combustionProperties"),
    ),
    SearchSource(
        key="cfd_online",
        label="CFD Online Forums",
        description="Большое открытое сообщество по Fluent, OpenFOAM и реакционным CFD-задачам; полезно для диагностики практических кейсов.",
        landing_url="https://www.cfd-online.com/Forums/",
        sites=("cfd-online.com",),
        domains=("cfd", "chemical_reactions"),
        software=("ANSYS Fluent", "OpenFOAM", "blueCFD-Core"),
        query_hints=("forum", "boundary conditions", "chemistry"),
    ),
    SearchSource(
        key="ascon_forum",
        label="Форум АСКОН / КОМПАС-3D",
        description="Практика по КОМПАС-3D, подготовке геометрии, импортам и параметрическим CAD-вопросам.",
        landing_url="https://forum.ascon.ru/",
        sites=("forum.ascon.ru",),
        software=("КОМПАС-3D",),
        query_hints=("компас-3d", "импорт step", "параметризация"),
    ),
    SearchSource(
        key="tflex_forum",
        label="Форум T-FLEX",
        description="Открытое сообщество T-FLEX по параметризации, сборкам и CAD-подготовке.",
        landing_url="https://www.tflex.ru/forum/",
        sites=("tflex.ru",),
        software=("T-FLEX CAD",),
        query_hints=("t-flex cad", "параметризация", "сборка"),
    ),
    SearchSource(
        key="grabcad",
        label="GrabCAD Community",
        description="Открытое CAD/CAE-сообщество, где удобно искать практические обходные пути и пользовательские кейсы.",
        landing_url="https://grabcad.com/questions",
        sites=("grabcad.com",),
        software=("ANSYS Mechanical", "CADFlo", "КОМПАС-3D", "T-FLEX CAD"),
        query_hints=("forum", "cad model", "workflow"),
    ),
)


DOMAIN_HINTS: dict[str, tuple[str, ...]] = {
    "chemical_reactions": ("reaction mechanism", "arrhenius", "stoichiometry", "kinetics"),
    "cfd": ("solver setup", "boundary conditions", "mesh"),
    "structural": ("contacts", "mesh convergence", "boundary conditions"),
    "dem": ("contact model", "calibration", "bulk behavior"),
}


SOFTWARE_HINTS: dict[str, tuple[str, ...]] = {
    "ANSYS Fluent": ("fluent", "species transport", "finite-rate chemistry"),
    "Ansys Chemkin": ("chemkin", "reaction mechanism"),
    "OpenFOAM": ("openfoam", "reactingFoam"),
    "blueCFD-Core": ("bluecfd", "reactingFoam"),
    "КОМПАС-3D": ("компас-3d",),
    "T-FLEX CAD": ("t-flex cad",),
    "CADFlo": ("cadflo",),
}


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower().replace("ё", "е")).strip()


def _tokenize(text: str) -> list[str]:
    tokens: list[str] = []
    for token in re.findall(r"[a-zа-я0-9+\-_/]+", _normalize(text)):
        if len(token) < 3 or token in STOPWORDS:
            continue
        if token not in tokens:
            tokens.append(token)
    return tokens


def _strip_command_prefix(text: str) -> str:
    lowered = _normalize(text)
    for prefix in ("/search", "/sources"):
        if lowered.startswith(prefix):
            return text[len(prefix) :].strip()
    return text


def _focus_terms(analysis: RequestAnalysis) -> list[str]:
    terms = _tokenize(_strip_command_prefix(analysis.original_text))
    for domain in analysis.domains:
        for hint in DOMAIN_HINTS.get(domain, ()):
            for token in _tokenize(hint):
                if token not in terms:
                    terms.append(token)
    for software in analysis.software:
        for hint in SOFTWARE_HINTS.get(software, ()):
            for token in _tokenize(hint):
                if token not in terms:
                    terms.append(token)
    return terms[:10]


def _source_score(source: SearchSource, analysis: RequestAnalysis) -> int:
    score = 0
    score += 3 * len(set(source.domains) & set(analysis.domains))
    software_overlap = set(source.software) & set(analysis.software)
    score += 3 * len(software_overlap)
    if software_overlap and source.software:
        score += max(0, 3 - len(source.software))
    if analysis.asks_for_search:
        score += 1
    if "chemical_reactions" in analysis.domains and source.key in {"ansys_help", "ansys_forum", "chemkin", "openfoam_docs", "cfd_online"}:
        score += 2
    return score


def _build_search_query(source: SearchSource, terms: list[str]) -> str:
    site_scope = f"site:{source.sites[0]}"
    query_terms = terms[:6]
    for hint in source.query_hints:
        for token in _tokenize(hint):
            if token not in query_terms:
                query_terms.append(token)
        if len(query_terms) >= 9:
            break
    return f"{site_scope} {' '.join(query_terms[:9])}".strip()


def build_search_guidance(analysis: RequestAnalysis, limit: int = 6) -> list[str]:
    scored_sources = [
        (score, source)
        for source in SOURCE_CATALOG
        if (score := _source_score(source, analysis)) > 0
    ]
    scored_sources.sort(key=lambda item: (-item[0], item[1].label))
    terms = _focus_terms(analysis)
    if not terms:
        terms = ["engineering", "modeling"]

    guidance: list[str] = []
    for _, source in scored_sources[:limit]:
        query = _build_search_query(source, terms)
        search_url = f"https://duckduckgo.com/?q={quote_plus(query)}"
        guidance.append(
            f"{source.label}: {source.description} Базовая ссылка: {source.landing_url}. Поисковый запрос: `{query}`. Быстрый поиск: {search_url}"
        )
    return guidance

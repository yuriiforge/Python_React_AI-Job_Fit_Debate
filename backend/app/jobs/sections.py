"""Splits a pasted job description into sections by its headings.

Only headings we recognise start a new section. Every other line stays where it was, so nothing
is lost: text without known headings ends up in "other".
"""

import re
from enum import StrEnum

from pydantic import BaseModel


class SectionKind(StrEnum):
    REQUIREMENTS = "requirements"
    RESPONSIBILITIES = "responsibilities"
    BENEFITS = "benefits"
    COMPANY = "company"
    OTHER = "other"


class JobSection(BaseModel):
    kind: SectionKind
    # The original heading. It matters: "Nice to have" is not the same as "Must have".
    heading: str | None
    text: str


# The patterns below ignore plain spaces, so a real space is written as "\ "
ADJECTIVE = (
    r"(?:(?:key|main|minimum|basic|preferred|required|additional|desired|desirable|essential"
    r"|technical|hard|soft|core|job|role|position|your|our|the|primary|general|professional"
    r"|основні|ключові|головні|наші|твої|ваші|необхідні|обов'язкові|додаткові|бажані|технічні"
    r"|професійні)\ )*"
)
YOU = r"you(?:'ll|\ will|'re|\ are|'ve|\ have)?"

HEADINGS = {
    SectionKind.REQUIREMENTS: rf"""
        {ADJECTIVE}(?:requirements|qualifications|skills|experience|expectations|competencies)
          (?:\ (?:for|from|to|of)\ .*)?
        | {ADJECTIVE}(?:skills|qualifications|experience|requirements)\ (?:and|&)
          \ (?:skills|qualifications|experience|requirements|competencies)
        | (?:must|nice|good|great)[ -](?:to[ -])?haves?
        | (?:will\ be|would\ be|as|considered)?\ ?an?\ (?:big\ )?(?:plus|advantage)
        | bonus\ (?:points|skills)(?:\ (?:for|if.*))?
        | what\ we(?:'re|\ are)?\ (?:expect|need|require|look(?:ing)?\ for)(?:\ (?:from|in)\ you)?
        | we(?:'re|\ are)?\ (?:expect|look(?:ing)?\ for)(?:\ (?:from\ )?you)?
        | what\ {YOU}\ (?:need|bring|bringing|got)(?:\ to\ .*)?
        | what\ {YOU}
        | who\ {YOU} | (?:the\ |our\ |your\ )?ideal\ candidate(?:\ .*)?
        | {YOU}(?:\ be)?\ (?:an?\ )?(?:great|good|perfect)\ (?:fit|match|candidate)(?:\ .*)?
        | plus(?:es)?
        | who\ we(?:'re|\ are)\ looking\ for
        | about\ you | you\ have | your\ (?:profile|background)
        | {ADJECTIVE}(?:вимоги|навички|кваліфікація|очікування)(?:\ до\ .*)?
        | (?:що\ |чого\ )?(?:ми\ )?(?:очікуємо|чекаємо)(?:\ від\ (?:тебе|вас|кандидат\w+))?
        | (?:необхідний\ |твій\ |ваш\ )?досвід(?:\ (?:та|і|й)\ (?:навички|вміння|знання))?
        | кого\ ми\ шукаємо | (?:про|від)\ (?:тебе|вас) | що\ потрібно
        | (?:буде|будуть|вважатиметься)\ (?:великим\ )?(?:плюсом|перевагою)
    """,
    SectionKind.RESPONSIBILITIES: rf"""
        {ADJECTIVE}(?:responsibilities|duties|tasks)(?:\ (?:and|&)\ duties)?
        | what\ {YOU}\ (?:do|be\ doing|doing|work\ on|be\ working\ on)
        | what\ will\ you\ (?:do|be\ doing)
        | your\ (?:tasks|responsibilities|duties)\ (?:will\ )?(?:include|be)
        | {YOU}(?:\ be)?
        | (?:about\ )?(?:the|this|your)\ (?:role|job|position)
        | (?:role|job|position)\ (?:overview|summary|description)
        | your\ (?:mission|impact)
        | {ADJECTIVE}(?:обов'язки|задачі|завдання)
        | (?:чим|що)\ (?:ти|ви|потрібно)\ ?(?:будеш|будете)?\ ?(?:займати\w+|робити\w*)
        | що\ (?:потрібно|треба)\ робити | про\ (?:роль|позицію|вакансію)
    """,
    SectionKind.BENEFITS: rf"""
        (?:what\ )?we\ (?:offer|provide)(?:\ you)?
        | {ADJECTIVE}(?:benefits|perks|compensation)
          (?:\ (?:and|&)\ (?:benefits|perks|compensation|salary))?
        | what(?:'s|\ is)\ in\ it\ for\ you | what\ {YOU}\ get | why\ (?:join\ us|us)
        | (?:що\ )?(?:ми\ )?пропонуємо | {ADJECTIVE}(?:переваги|бонуси|бенефіти|умови)(?:\ роботи)?
        | salary(?:\ (?:and|&)\ .*)? | (?:компанія|з\ нас|від\ нас)(?:\ пропону\w+)?
        | що\ (?:ти|ви)\ отрима\w+
        | чому\ (?:ми|варто\ .*)
    """,
    SectionKind.COMPANY: r"""
        (?:about|who)\ (?:us|we\ are|the\ (?:company|team|project|product|client)
          |our\ (?:company|team|project|product|client))
        | company\ (?:overview|description|profile) | (?:our|the)\ (?:team|company|mission|project)
        | про\ (?:нас|компанію|команду|про[єе]кт|продукт|клієнта) | хто\ ми
    """,
    SectionKind.OTHER: r"""
        how\ to\ apply
        | (?:our\ |the\ )?(?:hiring|interview|selection|recruitment)\ (?:process|stages)
        | equal\ opportunit(?:y|ies).* | (?:our\ |the\ )?(?:tech(?:nology|nical)?\ )?stack
        | (?:location|contacts?) | additional\ information
        | (?:етапи|процес)\ (?:відбору|співбесіди|найму) | як\ (?:податися|відгукнутися)
        | (?:наш\ )?(?:технологічний\ )?стек | контакти | локація
    """,
}
HEADING_PATTERNS = {
    kind: re.compile(pattern, re.IGNORECASE | re.VERBOSE) for kind, pattern in HEADINGS.items()
}
MAX_HEADING_CHARS = 70
BULLET = re.compile(r"[-–—•·●▪◦‣✓✔+]|\*(?!\*)")


def split_sections(text: str) -> list[JobSection]:
    """Split normalized text into sections, in their original order."""
    sections: list[JobSection] = []
    kind, heading, lines = SectionKind.OTHER, None, list[str]()

    def close_section() -> None:
        body = "\n".join(lines).strip()
        if body or heading:
            sections.append(JobSection(kind=kind, heading=heading, text=body))

    for line in text.splitlines():
        found = _parse_heading(line)
        if found is None:
            lines.append(line)
            continue
        close_section()
        kind, heading, rest = found
        lines = [rest] if rest else []
    close_section()
    return sections


def _parse_heading(line: str) -> tuple[SectionKind, str, str] | None:
    """Return the kind, the heading and any text after it on the same line."""
    if BULLET.match(line):
        return None
    if len(line) <= MAX_HEADING_CHARS and (kind := _heading_kind(line)):
        return kind, line, ""
    # "Requirements: Python, 5 years"
    heading, colon, rest = line.partition(":")
    if colon and len(heading) <= MAX_HEADING_CHARS and (kind := _heading_kind(heading)):
        return kind, heading + colon, rest.strip()
    return None


def _heading_kind(line: str) -> SectionKind | None:
    # Drop Markdown, emoji, numbering and punctuation around the words
    words = re.sub(r"^[\W\d_]+|[\W\d_]+$", "", re.sub(r"[’ʼ`]", "'", line))
    words = re.sub(r"\s*\([^()]*$", "", words)  # "Requirements (must have)"
    if not words:
        return None
    return next((kind for kind, p in HEADING_PATTERNS.items() if p.fullmatch(words)), None)

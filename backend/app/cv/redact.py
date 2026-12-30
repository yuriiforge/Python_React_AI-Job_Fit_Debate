"""Removes contact data from a CV before it is stored or sent to any LLM provider.

When a rule is unsure, it removes too much rather than too little. The exceptions are dates and
technology names: the debate needs them, and they are easy to confuse with phones and links.
"""

import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

from app.cv.extract import normalize_text


class NameRequiredError(ValueError):
    """No usable name was given. The message is safe to show to the user."""


class ContactKind(StrEnum):
    NAME = "name"
    EMAIL = "email"
    PHONE = "phone"
    ADDRESS = "address"
    LINK = "link"
    BIRTH_DATE = "birth_date"

    @property
    def placeholder(self) -> str:
        return f"[{self.value.upper()}]"


@dataclass(frozen=True)
class RedactedText:
    text: str
    removed: dict[ContactKind, int]


# The lookbehinds here also keep matching fast: no retry from the middle of a long word
EMAIL = re.compile(r"(?<![\w.+%'-])[\w.+%'-]+@[\w-]+(?:\.[\w-]+)+")

PROFILE_SITES = (
    r"(?:linkedin|github|gitlab|facebook|instagram|twitter|x|medium|leetcode|kaggle|codepen"
    r"|dribbble|hackerrank|stackoverflow|youtube|behance|bitbucket|djinni|dou|dev|t)"
    r"\.(?:com|net|org|co|io|ua|to|me)"
)
# PDFs break long links after a hyphen, so a link may continue on the next line
LINK_TAIL = r"[^\s|,;<>()]*(?:(?<=-)\n[^\s|,;<>()]+)*"
LINK = re.compile(
    rf"""
    (?:https?://|www\.){LINK_TAIL}
    | (?<![\w.@-])(?:[\w-]+\.)*{PROFILE_SITES}\b{LINK_TAIL}
    # Any other site with a path, but not Node.js/Express or ASP.NET/C#
    | (?<![\w.@-])(?!(?:asp\.net|socket\.io)\b)
      (?:[\w-]+\.)+(?!(?:js|ts|py)\b)[a-z]{{2,}}/{LINK_TAIL}
    | (?<![\w.@/])@\w{{3,}}(?![\w/])  # a user name, but not a package such as @angular/core
    """,
    re.IGNORECASE | re.VERBOSE,
)
MESSENGER = re.compile(
    r"\b(telegram|skype|viber|whatsapp|discord|linkedin|github|телеграм|скайп|вайбер)"
    r"([^\S\n]*:[^\S\n]*)(?!\[|actions\b|copilot\b)[^\s|,;]+",
    re.IGNORECASE,
)

STREET_UA = (
    r"(?:вул\.|вулиця|просп\.|пр-т|проспект|бульв\.|бульвар|пров\.|провулок|пл\.)"
    r"[^\S\n]*[^\n,|·]{2,40}?,?[^\S\n]*(?:буд\.?[^\S\n]*)?\d{1,4}(?:[/-]\d{1,4})?[а-яіїє]?\b"
)
STREET_WORD = r"(?:Street|St\b\.?|Avenue|Ave\b\.?|Road|Rd\b\.?|Boulevard|Blvd\b\.?|Lane|Drive)"
# "Lane 2" and "Drive 2021" are rarely addresses, so only these may stand before the number
STREET_WORD_BEFORE_NUMBER = r"(?:Street|St\b\.?|Avenue|Ave\b\.?)"
STREET_NAME = r"(?:[A-Z][\w'’.-]*[^\S\n]+){1,3}"
FLAT = r"(?:,?[^\S\n]*(?:кв\.?|квартира|apt\.?|apartment|flat|unit)[^\S\n]*\d+)?"
ADDRESS = re.compile(
    rf"(?:\b(?i:{STREET_UA})"
    rf"|\b\d{{1,5}}[A-Za-z]?(?:/\d+)?,?[^\S\n]+{STREET_NAME}{STREET_WORD}"
    rf"|\b{STREET_NAME}{STREET_WORD_BEFORE_NUMBER},?[^\S\n]*\d{{1,3}}\b(?:/\d+)?)(?i:{FLAT})"
)
TOKEN = re.compile(r"\w(?:[\w.-]*\w)?")
ADDRESS_LABEL = re.compile(
    r"^((?:home |current )?address|адреса(?: проживання)?|місце проживання)"
    r"([^\S\n]*:[^\S\n]*)\S.*$",
    re.IGNORECASE | re.MULTILINE,
)

BIRTH_DATE = re.compile(
    r"\b(date of birth|birth ?date|birthday|dob|born|дата народження|народи(?:вся|лася))"
    r"(\s*[:–—-]?\s*)(?!\[)[^\n|;·]{0,20}?\b(?:19|20)\d{2}\b(?:-\d\d-\d\d)?",
    re.IGNORECASE,
)

PHONE_CANDIDATE = re.compile(r"(?<![\w+])\+?\(?\d(?:[^\S\n]|[\d()./‐‑–—-]){6,}\d\b")
STARTS_WITH_DATE = re.compile(r"(?:\d{1,2}[\s./-]){0,2}(?:19|20)\d{2}\b")
GROUPED_NUMBER = re.compile(r"\d{1,3}(?:[ .]\d{3})+")  # 1 000 000 000, also an IP address


def redact_contacts(text: str, names: Sequence[str]) -> RedactedText:
    """Replace contact data with placeholders such as [EMAIL].

    `names` are the spellings of the owner's name, for example in Ukrainian and in English.
    No pattern can find names reliably, so the caller has to provide them.
    """
    name_parts = _split_names(names)
    if not name_parts:
        raise NameRequiredError("Enter your name as it is written in the CV.")

    removed: Counter[ContactKind] = Counter()

    def replace(pattern: re.Pattern[str], kind: ContactKind, source: str) -> str:
        result, count = pattern.subn(kind.placeholder, source)
        removed[kind] += count
        return result

    def replace_labelled(pattern: re.Pattern[str], kind: ContactKind, source: str) -> str:
        result, count = pattern.subn(rf"\1\2{kind.placeholder}", source)
        removed[kind] += count
        return result

    def replace_phone(match: re.Match[str]) -> str:
        if not _is_phone(match[0]):
            return match[0]
        removed[ContactKind.PHONE] += 1
        return ContactKind.PHONE.placeholder

    def replace_handle(match: re.Match[str]) -> str:
        if not (re.search(r"[._\d]", match[0]) and handle.search(match[0])):
            return match[0]
        removed[ContactKind.LINK] += 1
        return ContactKind.LINK.placeholder

    handle = _handle_pattern(name_parts)
    text = normalize_text(text)
    text = replace(EMAIL, ContactKind.EMAIL, text)
    text = replace(LINK, ContactKind.LINK, text)
    text = TOKEN.sub(replace_handle, text)
    text = replace_labelled(MESSENGER, ContactKind.LINK, text)
    text = replace_labelled(ADDRESS_LABEL, ContactKind.ADDRESS, text)
    text = replace(ADDRESS, ContactKind.ADDRESS, text)
    text = replace_labelled(BIRTH_DATE, ContactKind.BIRTH_DATE, text)
    text = PHONE_CANDIDATE.sub(replace_phone, text)
    text = replace(_name_pattern(name_parts), ContactKind.NAME, text)
    return RedactedText(text=text, removed={kind: n for kind, n in removed.items() if n})


def _is_phone(candidate: str) -> bool:
    digits = sum(char.isdigit() for char in candidate)
    if candidate.startswith(("+", "(+")):
        return 8 <= digits <= 15
    if STARTS_WITH_DATE.match(candidate) or GROUPED_NUMBER.fullmatch(candidate):
        return False
    return digits >= 9


def _split_names(names: Sequence[str]) -> list[str]:
    parts = {
        part.strip(".,") for name in names for part in normalize_text(name).split() if part.strip()
    }
    # A single letter is an initial: removing it everywhere would damage the text
    return sorted((part for part in parts if len(part) > 1), key=len, reverse=True)


def _escape_name(part: str) -> str:
    return re.sub(r"['’ʼ`]", "['’ʼ`]", re.escape(part))


def _name_pattern(parts: list[str]) -> re.Pattern[str]:
    """Each part of the name, capitalised or in upper case.

    Lower case is left alone, because names like Will or Mark are also ordinary words.
    """
    spellings = {
        spelling
        for part in parts
        for spelling in (
            part,
            part.title(),
            part[:1].upper() + part[1:].lower(),
            part.upper(),
            " ".join(part.upper()),  # O L E N A, a common heading style
        )
    }
    options = "|".join(_escape_name(s) for s in sorted(spellings, key=len, reverse=True))
    one = rf"(?<!\w)(?:{options})(?!\w)"
    return re.compile(rf"{one}(?:\s+{one})*")


def _handle_pattern(parts: list[str]) -> re.Pattern[str]:
    """Finds the name inside user names and personal sites, such as olena.dev or olena_p."""
    options = [_escape_name(part) for part in parts if len(part) >= 5]
    # Short names are part of many words (art, start), so they must stand on their own
    options += [
        rf"(?<![^\W\d_]){_escape_name(part)}(?![^\W\d_])" for part in parts if 3 <= len(part) < 5
    ]
    return re.compile("|".join(options) or r"(?!)", re.IGNORECASE)

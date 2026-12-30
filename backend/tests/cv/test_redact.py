import time

import pytest

from app.cv.extract import MAX_TEXT_CHARS
from app.cv.redact import ContactKind, redact_contacts

NAMES = ["Olena Pryklad", "Олена Приклад"]


def redact(text: str, names: list[str] | None = None) -> str:
    return redact_contacts(text, names or NAMES).text


CV = """OLENA PRYKLAD
Backend Developer
Email: olena.pryklad+jobs@mail.example.com | +380 (50) 123-45-67 | 050 765 43 21
Address: 12 Khreshchatyk Street, apt. 4, Kyiv
www.linkedin.com/in/olena-
pryklad (LinkedIn) | github.com/opryklad | https://olena.example/cv?x=1 | olena.dev
Telegram: opryklad | @olena_dev
Date of birth: 12 March 1990

Experience
Acme, 03.2020 – 05.2023 (3 years): Olena led a team of 4 and shipped Node.js/Express services.
"""
CV_SECRETS = [
    *("olena", "pryklad", "mail.example", "123-45-67", "765 43"),
    *("1990", "khreshchatyk", "apt", "linkedin.com", "github.com", "cv?x"),
]


def test_no_contact_data_is_left_in_a_cv() -> None:
    result = redact_contacts(CV, NAMES)

    left = [secret for secret in CV_SECRETS if secret in result.text.lower()]
    assert left == []
    assert set(result.removed) == set(ContactKind)
    assert (
        "Acme, 03.2020 – 05.2023 (3 years): [NAME] led a team of 4 and shipped Node.js/Express"
        in result.text
    )


def test_redacting_twice_changes_nothing() -> None:
    once = redact(CV)

    assert redact(once) == once


@pytest.mark.parametrize(
    "phone",
    [
        "+380501234567",
        "+380 50 123 45 67",
        "+38 (050) 123-45-67",
        "(050) 123-45-67",
        "0501234567",
        "050.123.45.67",
        "050/123-45-67",
        "+1 415 555 0132",
        "415-555-0132",
        "+44 20 7946 0958",
        "+48 123 456 789",
    ],
)
def test_removes_phones(phone: str) -> None:
    assert redact(f"Phone: {phone}, Kyiv") == "Phone: [PHONE], Kyiv"


@pytest.mark.parametrize(
    "link",
    [
        "https://www.linkedin.com/in/someone/",
        "linkedin.com/in/someone",
        "ua.linkedin.com/in/someone",
        "https://github.com/someone",
        "t.me/someone",
        "behance.net/someone",
        "someone.example/portfolio",
        "@someone",
        "olena.dev",
        "olena_p",
        "pryklad92",
    ],
)
def test_removes_links_and_user_names(link: str) -> None:
    assert redact(f"Profile {link} | Kyiv") == "Profile [LINK] | Kyiv"


@pytest.mark.parametrize(
    "address",
    [
        "вул. Хрещатик, 22, кв. 5",
        "вулиця Лесі Українки 7а",
        "просп. Перемоги, буд. 10/2",
        "221B Baker Street",
        "12 Green Park Ave., apt 3",
        "Shevchenka St, 5",
    ],
)
def test_removes_street_address_and_keeps_city(address: str) -> None:
    assert redact(f"Kyiv, {address}") == "Kyiv, [ADDRESS]"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Олена Приклад, розробниця", "[NAME], розробниця"),
        ("ПРИКЛАД ОЛЕНА", "[NAME]"),
        ("O. Pryklad", "O. [NAME]"),
        ("OLENA\nPRYKLAD", "[NAME]"),
        ("O L E N A  P R Y K L A D", "[NAME]"),
        ("Рекомендація від Олена", "Рекомендація від [NAME]"),
    ],
)
def test_removes_names(text: str, expected: str) -> None:
    assert redact(text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Date of birth: 12.03.1990, Kyiv", "Date of birth: [BIRTH_DATE], Kyiv"),
        ("DOB 1990-03-12 | Kyiv", "DOB [BIRTH_DATE] | Kyiv"),
        ("Born: March 12, 1990", "Born: [BIRTH_DATE]"),
        ("Дата народження: 12 березня 1990 р.", "Дата народження: [BIRTH_DATE] р."),
    ],
)
def test_removes_birth_date(text: str, expected: str) -> None:
    assert redact(text) == expected
    assert redact(expected) == expected


def test_name_edge_cases() -> None:
    assert redact("Мар’яна О'Ніл", ["Мар'яна О’Ніл"]) == "[NAME]"
    assert redact("Anna-Maria McDonald, ANNA-MARIA", ["anna-maria McDonald"]) == "[NAME], [NAME]"
    # Ordinary words that match a name stay, unless they are capitalised
    assert redact("Will Mark: tests will mark errors", ["Will Mark"]) == (
        "[NAME]: tests will mark errors"
    )
    # A short name inside another word is not a match
    assert (
        redact("Artists. Then start_date, art.dev", ["Art"]) == "Artists. Then start_date, [LINK]"
    )
    assert redact("Olenka worked on Prykladna", NAMES) == "Olenka worked on Prykladna"


@pytest.mark.parametrize("names", [[], [""], [" . "], ["A"]])
def test_requires_a_name(names: list[str]) -> None:
    with pytest.raises(ValueError, match="name"):
        redact_contacts("text", names)


@pytest.mark.parametrize(
    "text",
    [
        "2019 – 2021",
        "2019 - 2021 (2 роки)",
        "03.2020 – 05.2023",
        "03/2020 - 05/2023",
        "09 2019 – 05 2021",
        "15.03.2021 – 20.05.2024",
        "2020-03-15 - 2021-04-20",
        "Березень 2021 – травень 2024",
        "Saved $1 000 000 000 and served 10 000 000 users",
        "Server 192.168.100.100",
        "Node.js/Express, Vue.js/React, ASP.NET/C#, .NET/C#, Socket.io/Redis, CI/CD, TCP/IP",
        "Next.js, Three.js, T-SQL, C++, Python 3.12, HTTP/2, ISO/IEC 27001:2013",
        "Google Drive, AWS Lambda, Road map, Wall of 5 screens",
        "English B2, GPA 4.8/5.0, 24/7 support",
        "GitHub Actions, Telegram bot, Discord API",
        "CI/CD: GitHub: Actions",
        "площа складу 500 м2",
        "Fast Lane 2 project, Google Drive 2021",
        "import from @angular/core",
        "Worked at booking.com and monobank.ua",
    ],
)
def test_keeps_dates_numbers_and_technologies(text: str) -> None:
    assert redact(text) == text


@pytest.mark.parametrize(
    "piece", ["a", "a.", "a_", "a-", "1 ", "1.", "A ", "www.a-\n", "вул. а ", "+"]
)
def test_repetitive_text_does_not_block_the_server(piece: str) -> None:
    text = piece * (MAX_TEXT_CHARS // len(piece))

    started = time.perf_counter()
    redact(text)

    assert time.perf_counter() - started < 2  # normally well under 0.2 s

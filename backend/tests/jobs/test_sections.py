import pytest

from app.jobs.sections import SectionKind, split_sections

R, D, B, C, O = (  # noqa: E741
    SectionKind.REQUIREMENTS,
    SectionKind.RESPONSIBILITIES,
    SectionKind.BENEFITS,
    SectionKind.COMPANY,
    SectionKind.OTHER,
)

ENGLISH_JOB = """Senior Backend Engineer
Remote, full-time

About us
We build payment tools. Our team has 40 people.

What you’ll do:
- Design APIs
- Own the requirements process with product managers

## Requirements
Backend:
- 5+ years of Python
- Benefits calculation experience

**Nice to have**
- Kafka

🎁 Benefits & perks
- 25 days of vacation

How to apply
Send us your CV."""

UKRAINIAN_JOB = """Python-розробник
Про компанію
Ми робимо сервіс доставки.
Обов’язки:
• розробка API
Вимоги до кандидата:
• від 3 років досвіду
Буде плюсом
• Docker
Ми пропонуємо
• гнучкий графік"""


def outline(text: str) -> list[tuple[SectionKind, str | None, str]]:
    return [(s.kind, s.heading, s.text) for s in split_sections(text)]


def test_splits_english_job() -> None:
    assert outline(ENGLISH_JOB) == [
        (O, None, "Senior Backend Engineer\nRemote, full-time"),
        (C, "About us", "We build payment tools. Our team has 40 people."),
        (
            D,
            "What you’ll do:",
            "- Design APIs\n- Own the requirements process with product managers",
        ),
        (
            R,
            "## Requirements",
            "Backend:\n- 5+ years of Python\n- Benefits calculation experience",
        ),
        (R, "**Nice to have**", "- Kafka"),
        (B, "🎁 Benefits & perks", "- 25 days of vacation"),
        (O, "How to apply", "Send us your CV."),
    ]


def test_splits_ukrainian_job() -> None:
    assert [(kind, heading) for kind, heading, _ in outline(UKRAINIAN_JOB)] == [
        (O, None),
        (C, "Про компанію"),
        (D, "Обов’язки:"),
        (R, "Вимоги до кандидата:"),
        (R, "Буде плюсом"),
        (B, "Ми пропонуємо"),
    ]


def test_heading_with_text_on_the_same_line() -> None:
    assert outline("Requirements: Python, 5 years\nWe offer: remote work") == [
        (R, "Requirements:", "Python, 5 years"),
        (B, "We offer:", "remote work"),
    ]


def test_text_without_headings_is_other() -> None:
    text = "We need a developer.\nYou should know Python."

    assert outline(text) == [(O, None, text)]


@pytest.mark.parametrize("text", [ENGLISH_JOB, UKRAINIAN_JOB, "Requirements", "a\n\nBenefits\n\n"])
def test_no_line_is_lost(text: str) -> None:
    rebuilt = [
        line for s in split_sections(text) for line in [s.heading or "", *s.text.splitlines()]
    ]

    assert [line for line in rebuilt if line] == [line for line in text.splitlines() if line]


@pytest.mark.parametrize(
    ("heading", "kind"),
    [
        ("REQUIREMENTS", R),
        ("Minimum qualifications:", R),
        ("Skills and Experience", R),
        ("What we expect from you", R),
        ("What we're looking for", R),
        ("Who you are", R),
        ("What you'll need", R),
        ("Will be a plus:", R),
        ("Must-have", R),
        ("Ми очікуємо від тебе:", R),
        ("Необхідні навички", R),
        ("Кого ми шукаємо", R),
        ("Requirements (must have)", R),
        ("Expectations from candidate", R),
        ("Ideal candidate", R),
        ("You'll be a great fit if you have:", R),
        ("Від тебе", R),
        ("What will you do?", D),
        ("Your tasks will include:", D),
        ("Salary", B),
        ("Що ти отримаєш", B),
        ("Additional information", O),
        ("Key Responsibilities", D),
        ("What you will be doing", D),
        ("You will:", D),
        ("About the role", D),
        ("Job Description", D),
        ("Чим ти будеш займатися", D),
        ("Що ви будете робити?", D),
        ("Основні задачі", D),
        ("What we offer", B),
        ("Perks and benefits", B),
        ("Що ми пропонуємо:", B),
        ("Умови роботи", B),
        ("Who we are", C),
        ("Про проєкт", C),
        ("Our hiring process", O),
        ("Етапи відбору", O),
    ],
)
def test_recognises_heading(heading: str, kind: SectionKind) -> None:
    assert outline(f"{heading}\ntext") == [(kind, heading, "text")]


@pytest.mark.parametrize(
    "line",
    [
        "- Requirements",
        "Experience with Python and Django",
        "You will work with a team of five engineers.",
        "We offer a unique chance to grow",
        "Benefits administration systems",
        "Python:",
        "We are looking for a Python developer to join our team",
        "Experience (Python)-driven teams",
        "Plus size retail knowledge",
        "Salary calculation services",
        "Our team ships every day",
        "Досвід роботи з Python від 3 років",
        "***",
        "",
    ],
)
def test_ordinary_line_is_not_a_heading(line: str) -> None:
    assert [kind for kind, _, _ in outline(f"Requirements\n{line}\nx")] == [R]

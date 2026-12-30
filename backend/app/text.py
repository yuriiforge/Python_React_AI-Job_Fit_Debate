import re
import unicodedata


def normalize_text(text: str) -> str:
    """Make text from different formats look the same, so quotes can be matched later."""
    text = unicodedata.normalize("NFKC", text)  # for example, PDFs store "fi" as one character
    # Control characters and broken Unicode: Postgres can't store some of them
    text = re.sub(r"[\x00-\x08\x0e-\x1b\x1f\x7f-\x84\x86-\x9f\ud800-\udfff]", "", text)
    text = re.sub(r"[\u00ad\u200b-\u200d\u2060\ufeff]", "", text)  # invisible characters
    lines = [re.sub(r"[^\S\n]+", " ", line).strip() for line in text.splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()

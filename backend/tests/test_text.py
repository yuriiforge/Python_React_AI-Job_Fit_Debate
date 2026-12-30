from app.text import normalize_text


def test_normalize_text() -> None:
    raw = "\ufeff\x00\ud800Pro\ufb01le\u00a0 and\tskills \r\n\r\n\r\n\r\n co\u00adoperation\u200b "

    assert normalize_text(raw) == "Profile and skills\n\ncooperation"

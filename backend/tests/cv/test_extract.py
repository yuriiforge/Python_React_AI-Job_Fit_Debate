import io
import zipfile

import pytest
from docx import Document
from fpdf import FPDF
from pypdf import PdfReader, PdfWriter

from app.cv import extract
from app.cv.extract import CvFileError, extract_text, normalize_text

CV_LINES = [
    "Backend developer with experience in payments and logistics",
    "Acme, 2020-2023: built order processing in Python and Postgres",
]


def make_pdf(lines: list[str], pages: int = 1) -> bytes:
    pdf = FPDF()
    pdf.set_font("helvetica", size=11)
    for _ in range(pages):
        pdf.add_page()
        for line in lines:
            pdf.cell(text=line, new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())


def encrypt_pdf(data: bytes, user_password: str) -> bytes:
    writer = PdfWriter(clone_from=PdfReader(io.BytesIO(data)))
    writer.encrypt(user_password, owner_password="owner", algorithm="AES-256")  # noqa: S106
    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()


def make_docx() -> bytes:
    document = Document()
    document.add_paragraph(CV_LINES[0])
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).merge(table.cell(0, 1)).text = "Skills"
    table.cell(1, 0).text = "Python"
    table.cell(1, 1).text = "Досвід: п'ять років"
    document.add_paragraph(CV_LINES[1])
    output = io.BytesIO()
    document.save(output)
    return output.getvalue()


def make_zip(files: dict[str, bytes]) -> bytes:
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return output.getvalue()


def test_reads_pdf() -> None:
    assert extract_text(make_pdf(CV_LINES)).splitlines() == CV_LINES


def test_reads_docx_with_tables_in_order() -> None:
    assert extract_text(make_docx()).splitlines() == [
        CV_LINES[0],
        "Skills",
        "Python",
        "Досвід: п'ять років",
        CV_LINES[1],
    ]


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "utf-16"])
def test_reads_plain_text(encoding: str) -> None:
    text = "Розробник Python із досвідом у платежах та логістиці, п'ять років роботи"

    assert extract_text(text.encode(encoding)) == text


def test_pdf_protected_only_from_editing_is_readable() -> None:
    data = encrypt_pdf(make_pdf(CV_LINES), user_password="")

    assert extract_text(data).splitlines() == CV_LINES


def test_rejects_pdf_with_password() -> None:
    data = encrypt_pdf(make_pdf(CV_LINES), user_password="secret")  # noqa: S106

    with pytest.raises(CvFileError, match="password"):
        extract_text(data)


def test_rejects_docx_that_unpacks_too_large(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(extract, "MAX_UNZIPPED_BYTES", 1000)

    with pytest.raises(CvFileError, match="too large"):
        extract_text(make_zip({"word/document.xml": b"0" * 1001}))


@pytest.mark.parametrize(
    ("data", "message"),
    [
        pytest.param(b"", "Almost no text", id="empty"),
        pytest.param(make_pdf([]), "Almost no text", id="pdf-without-text"),
        pytest.param(make_pdf(CV_LINES, pages=21), "more than 20 pages", id="long-pdf"),
        pytest.param(b"%PDF-1.7 broken", "damaged", id="broken-pdf"),
        pytest.param(make_docx()[:2000], "damaged", id="broken-docx"),
        pytest.param(make_zip({"a.txt": b"a"}), "not supported", id="other-zip"),
        pytest.param(b"\x89PNG\r\n\x1a\n\x00\x00", "not supported", id="image"),
        pytest.param(b"a" * (extract.MAX_FILE_BYTES + 1), "larger than 5 MB", id="large-file"),
        pytest.param(b"a" * (extract.MAX_TEXT_CHARS + 1), "longer than", id="long-text"),
    ],
)
def test_rejects_unusable_files(data: bytes, message: str) -> None:
    with pytest.raises(CvFileError, match=message):
        extract_text(data)


def test_normalize_text() -> None:
    raw = "\ufeff\x00\ud800Pro\ufb01le\u00a0 and\tskills \r\n\r\n\r\n\r\n co\u00adoperation\u200b "

    assert normalize_text(raw) == "Profile and skills\n\ncooperation"

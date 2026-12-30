import io
import re
import unicodedata
import zipfile
from collections.abc import Iterator

from docx import Document
from docx.document import Document as DocxDocument
from docx.table import Table, _Cell
from pypdf import PasswordType, PdfReader

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_UNZIPPED_BYTES = 50 * 1024 * 1024
MAX_PDF_PAGES = 20
MAX_TEXT_CHARS = 50_000
MIN_LETTERS = 50


class CvFileError(ValueError):
    """The file can't be used as a CV. The message is safe to show to the user."""


def extract_text(data: bytes) -> str:
    """Return the plain text of a PDF, DOCX or text file.

    The type comes from the content, not from the file name, which can be wrong.
    """
    if len(data) > MAX_FILE_BYTES:
        raise CvFileError(f"The file is larger than {MAX_FILE_BYTES // 1024 // 1024} MB.")

    if data.startswith(b"%PDF-"):
        raw = _read_pdf(data)
    elif data.startswith(b"PK\x03\x04"):
        raw = _read_docx(data)
    else:
        raw = _read_plain_text(data)

    return clean_text(raw)


def clean_text(raw: str) -> str:
    """Normalize the text and check that it can be a CV."""
    text = normalize_text(raw)
    if sum(char.isalpha() for char in text) < MIN_LETTERS:
        raise CvFileError("Almost no text was found. If this is a scan, upload a text version.")
    if len(text) > MAX_TEXT_CHARS:
        raise CvFileError(f"The text is longer than {MAX_TEXT_CHARS:,} characters.")
    return text


def normalize_text(text: str) -> str:
    """Make text from different formats look the same, so quotes can be matched later."""
    text = unicodedata.normalize("NFKC", text)  # for example, PDFs store "fi" as one character
    # Control characters and broken Unicode: Postgres can't store some of them
    text = re.sub(r"[\x00-\x08\x0e-\x1b\x1f\x7f-\x84\x86-\x9f\ud800-\udfff]", "", text)
    text = re.sub(r"[\u00ad\u200b-\u200d\u2060\ufeff]", "", text)  # invisible characters
    lines = [re.sub(r"[^\S\n]+", " ", line).strip() for line in text.splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def _read_pdf(data: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(data))
        # Many PDFs are encrypted only against editing and open with an empty password
        locked = reader.is_encrypted and reader.decrypt("") is PasswordType.NOT_DECRYPTED
        if not locked:
            page_count = len(reader.pages)
            if page_count <= MAX_PDF_PAGES:
                return "\n\n".join(page.extract_text() for page in reader.pages)
    except Exception as error:  # a broken file can fail anywhere inside the parser
        raise CvFileError("The PDF file is damaged and can't be read.") from error
    if locked:
        raise CvFileError("The PDF file is protected with a password.")
    raise CvFileError(f"The PDF file has more than {MAX_PDF_PAGES} pages.")


def _read_docx(data: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            is_docx = "word/document.xml" in archive.namelist()
            unzipped_bytes = sum(item.file_size for item in archive.infolist())
        if is_docx and unzipped_bytes <= MAX_UNZIPPED_BYTES:
            return "\n".join(_docx_lines(Document(io.BytesIO(data))))
    except Exception as error:  # a broken file can fail anywhere inside the parser
        raise CvFileError("The DOCX file is damaged and can't be read.") from error
    if not is_docx:
        raise CvFileError("This file type is not supported. Use PDF, DOCX or plain text.")
    raise CvFileError("The DOCX file is too large when unpacked.")


def _docx_lines(container: DocxDocument | _Cell) -> Iterator[str]:
    """Paragraphs and table cells in reading order. Many CVs use tables for layout."""
    for block in container.iter_inner_content():
        if not isinstance(block, Table):
            yield block.text
            continue
        seen = set()  # a merged cell is returned once for every column and row it covers
        for row in block.rows:
            for cell in row.cells:
                if cell._tc not in seen:
                    seen.add(cell._tc)
                    yield from _docx_lines(cell)


def _read_plain_text(data: bytes) -> str:
    encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    try:
        text = data.decode(encoding)
    except UnicodeDecodeError:
        text = "\0"
    if "\0" in text:
        raise CvFileError("This file type is not supported. Use PDF, DOCX or UTF-8 plain text.")
    return text

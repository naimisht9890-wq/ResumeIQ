from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile

import fitz
from docx.opc.exceptions import PackageNotFoundError
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph

supported_extensions = {".pdf", ".docx", ".txt"}
MAX_RESUME_SIZE_MB = 10
MAX_RESUME_SIZE_BYTES = MAX_RESUME_SIZE_MB * 1024 * 1024
RESUME_SIZE_LIMIT_MESSAGE = (
    f"Resume file exceeds the {MAX_RESUME_SIZE_MB} MB limit."
)


class ResumeTooLargeError(ValueError):
    pass


def extract_resume_text(filename: str, file_bytes: bytes) -> str:
    """Extract plain text from a PDF, DOCX, or TXT resume."""

    extension = Path(filename).suffix.lower()

    if extension not in supported_extensions:
        supported = ", ".join(sorted(supported_extensions))
        raise ValueError(
            f"Unsupported file type: {extension or 'missing extension'}. "
            f"Supported types are: {supported}."
        )

    if not file_bytes:
        raise ValueError("The uploaded file is empty")

    if len(file_bytes) > MAX_RESUME_SIZE_BYTES:
        raise ResumeTooLargeError(RESUME_SIZE_LIMIT_MESSAGE)

    try:
        if extension == ".pdf":
            text = _extract_pdf_text(file_bytes)
        elif extension == ".docx":
            text = _extract_docx_text(file_bytes)
        else:
            text = _extract_txt_text(file_bytes)
    except (fitz.FileDataError, BadZipFile, PackageNotFoundError) as error:
        raise ValueError(
            "The uploaded file is invalid or corrupted."
        ) from error

    cleaned_text = _clean_text(text)

    if not cleaned_text:
        raise ValueError("No readable text was found in the uploaded file.")

    return cleaned_text


def detect_resume_layout_flags(
    filename: str,
    file_bytes: bytes,
) -> list[str]:
    """Detect common PDF/DOCX layout features that may affect ATS parsing."""

    extension = Path(filename).suffix.lower()
    if extension == ".docx":
        return _detect_docx_layout_flags(file_bytes)
    if extension == ".pdf":
        return _detect_pdf_layout_flags(file_bytes)
    return []


def _detect_docx_layout_flags(file_bytes: bytes) -> list[str]:
    document = Document(BytesIO(file_bytes))
    flags: list[str] = []
    if document.tables:
        flags.append(
            "Layout review: DOCX contains tables, which some ATS systems "
            "may parse inconsistently."
        )
    if document.inline_shapes:
        flags.append(
            "Layout review: DOCX contains images; essential resume text "
            "should also be available as selectable text."
        )
    if any(
        int(section._sectPr.xpath("./w:cols")[0].get(
            "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}num",
            "1",
        )) > 1
        for section in document.sections
        if section._sectPr.xpath("./w:cols")
    ):
        flags.append(
            "Layout review: DOCX contains a multi-column section."
        )
    return flags


def _detect_pdf_layout_flags(file_bytes: bytes) -> list[str]:
    document = fitz.open(stream=file_bytes, filetype="pdf")
    flags: list[str] = []
    try:
        for page_number, page in enumerate(document, start=1):
            if page.get_images(full=True):
                flags.append(
                    f"Layout review: PDF page {page_number} contains images; "
                    "essential resume text should also be selectable."
                )
            try:
                tables = page.find_tables().tables
            except (AttributeError, RuntimeError):
                tables = []
            if tables:
                flags.append(
                    f"Layout review: PDF page {page_number} may contain "
                    "tables that some ATS systems parse inconsistently."
                )
            if _pdf_page_has_columns(page):
                flags.append(
                    f"Layout review: PDF page {page_number} may use "
                    "multiple text columns."
                )
    finally:
        document.close()
    return list(dict.fromkeys(flags))


def _pdf_page_has_columns(page: fitz.Page) -> bool:
    text_lines: list[tuple[float, float, float, float]] = []
    page_text = page.get_text("dict")
    for block in page_text["blocks"]:
        if block.get("type") != 0:
            continue
        for line in block.get("lines", []):
            if any(span.get("text", "").strip() for span in line["spans"]):
                text_lines.append(line["bbox"])

    for index, left in enumerate(text_lines):
        for right in text_lines[index + 1:]:
            vertical_overlap = min(left[3], right[3]) - max(left[1], right[1])
            minimum_height = min(left[3] - left[1], right[3] - right[1])
            horizontal_gap = max(
                right[0] - left[2],
                left[0] - right[2],
            )
            if (
                minimum_height > 0
                and vertical_overlap / minimum_height >= 0.6
                and horizontal_gap >= 24
            ):
                return True
    return False


def _extract_pdf_text(file_bytes: bytes) -> str:
    """Extract text from all pages of a PDF."""

    document = fitz.open(stream=file_bytes, filetype="pdf")

    try:
        page_text = [page.get_text() for page in document]
    finally:
        document.close()

    return "\n".join(page_text)


def _extract_docx_text(file_bytes: bytes) -> str:
    """Extract paragraph and table text from a DOCX document."""

    document = Document(BytesIO(file_bytes))
    body_text: list[str] = []
    for child in document.element.body.iterchildren():
        if child.tag.endswith("}p"):
            paragraph_text = Paragraph(child, document).text.strip()
            if paragraph_text:
                body_text.append(paragraph_text)
        elif child.tag.endswith("}tbl"):
            table = Table(child, document)
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if cells:
                    body_text.append(" | ".join(cells))
    return "\n".join(body_text)


def _extract_txt_text(file_bytes: bytes) -> str:
    """Decode a plain-text resume."""

    return file_bytes.decode("utf-8", errors="replace")


def _clean_text(text: str) -> str:
    """Normalize whitespace while preserving separate lines."""

    lines = [line.strip() for line in text.splitlines()]
    non_empty_lines = [line for line in lines if line]

    return "\n".join(non_empty_lines)

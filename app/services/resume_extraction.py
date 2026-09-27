from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile

import fitz
from docx.opc.exceptions import PackageNotFoundError
from docx import Document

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


def _extract_pdf_text(file_bytes: bytes) -> str:
    """Extract text from all pages of a PDF."""

    document = fitz.open(stream=file_bytes, filetype="pdf")

    try:
        page_text = [page.get_text() for page in document]
    finally:
        document.close()

    return "\n".join(page_text)


def _extract_docx_text(file_bytes: bytes) -> str:
    """Extract paragraph text from a DOCX document."""

    document = Document(BytesIO(file_bytes))
    paragraphs = [
        paragraph.text
        for paragraph in document.paragraphs
        if paragraph.text.strip()
    ]

    return "\n".join(paragraphs)


def _extract_txt_text(file_bytes: bytes) -> str:
    """Decode a plain-text resume."""

    return file_bytes.decode("utf-8", errors="replace")


def _clean_text(text: str) -> str:
    """Normalize whitespace while preserving separate lines."""

    lines = [line.strip() for line in text.splitlines()]
    non_empty_lines = [line for line in lines if line]

    return "\n".join(non_empty_lines)
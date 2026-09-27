import unittest
from io import BytesIO

import fitz
from docx import Document

from app.services.resume_extraction import (
    MAX_RESUME_SIZE_BYTES,
    ResumeTooLargeError,
    extract_resume_text,
)


class ResumeExtractionTests(unittest.TestCase):
    def test_extracts_text_from_supported_formats(self) -> None:
        resume_text = "Alex Morgan\nSkills: Python, SQL"

        docx_stream = BytesIO()
        docx = Document()
        for line in resume_text.splitlines():
            docx.add_paragraph(line)
        docx.save(docx_stream)

        pdf = fitz.open()
        page = pdf.new_page()
        page.insert_text((72, 72), resume_text)
        pdf_bytes = pdf.tobytes()
        pdf.close()

        samples = (
            ("resume.txt", resume_text.encode("utf-8")),
            ("resume.docx", docx_stream.getvalue()),
            ("resume.pdf", pdf_bytes),
        )
        for filename, file_bytes in samples:
            with self.subTest(filename=filename):
                extracted = extract_resume_text(filename, file_bytes)
                self.assertIn("Alex Morgan", extracted)
                self.assertIn("Skills: Python, SQL", extracted)

    def test_rejects_empty_upload(self) -> None:
        with self.assertRaisesRegex(ValueError, "uploaded file is empty"):
            extract_resume_text("resume.txt", b"")

    def test_rejects_resume_over_size_limit(self) -> None:
        with self.assertRaises(ResumeTooLargeError):
            extract_resume_text(
                "resume.txt",
                b"a" * (MAX_RESUME_SIZE_BYTES + 1),
            )

    def test_rejects_unsupported_file_type(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unsupported file type"):
            extract_resume_text("resume.rtf", b"resume text")

    def test_rejects_corrupted_pdf_and_docx(self) -> None:
        for filename in ("resume.pdf", "resume.docx"):
            with self.subTest(filename=filename):
                with self.assertRaisesRegex(
                    ValueError,
                    "invalid or corrupted",
                ):
                    extract_resume_text(filename, b"not a valid document")

    def test_rejects_documents_without_readable_text(self) -> None:
        empty_docx = BytesIO()
        Document().save(empty_docx)

        pdf = fitz.open()
        pdf.new_page()
        empty_pdf = pdf.tobytes()
        pdf.close()

        for filename, file_bytes in (
            ("empty.docx", empty_docx.getvalue()),
            ("empty.pdf", empty_pdf),
            ("empty.txt", b" \n\t "),
        ):
            with self.subTest(filename=filename):
                with self.assertRaisesRegex(
                    ValueError,
                    "No readable text",
                ):
                    extract_resume_text(filename, file_bytes)


if __name__ == "__main__":
    unittest.main()

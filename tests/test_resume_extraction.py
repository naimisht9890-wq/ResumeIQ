import unittest
import base64
from io import BytesIO

import fitz
from docx import Document
from docx.oxml.ns import qn

from app.services.resume_extraction import (
    MAX_RESUME_SIZE_BYTES,
    ResumeTooLargeError,
    detect_resume_layout_flags,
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

    def test_detects_tables_and_multiple_columns_in_docx(self) -> None:
        document = Document()
        document.add_table(rows=1, cols=2)
        section_columns = document.sections[0]._sectPr.xpath("./w:cols")[0]
        section_columns.set(qn("w:num"), "2")
        output = BytesIO()
        document.save(output)

        flags = detect_resume_layout_flags("resume.docx", output.getvalue())

        self.assertTrue(any("contains tables" in flag for flag in flags))
        self.assertTrue(any("multi-column" in flag for flag in flags))

    def test_detects_images_in_docx(self) -> None:
        image_bytes = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8"
            "/x8AAwMCAO+/qWQAAAAASUVORK5CYII="
        )
        document = Document()
        document.add_picture(BytesIO(image_bytes))
        output = BytesIO()
        document.save(output)

        flags = detect_resume_layout_flags("resume.docx", output.getvalue())

        self.assertTrue(any("contains images" in flag for flag in flags))

    def test_detects_side_by_side_pdf_text_blocks(self) -> None:
        document = fitz.open()
        page = document.new_page()
        page.insert_text((54, 100), "Experience section")
        page.insert_text((320, 100), "Education section")
        pdf_bytes = document.tobytes()
        document.close()

        flags = detect_resume_layout_flags("resume.pdf", pdf_bytes)

        self.assertTrue(any("multiple text columns" in flag for flag in flags))


if __name__ == "__main__":
    unittest.main()

import unittest
from io import BytesIO

import fitz
from docx import Document

from app.models.schemas import (
    ContactInfo,
    ExperienceItem,
    Resume,
)
from app.services.resume_renderer import (
    render_resume_docx,
    render_resume_pdf,
)


class ResumeRendererTests(unittest.TestCase):
    def test_rendered_docx_is_valid_and_contains_resume_sections(self) -> None:
        resume = Resume(
            contact=ContactInfo(
                name="Jane Doe",
                email="jane@example.com",
            ),
            summary="Backend engineer experienced in APIs.",
            skills=["Python", "FastAPI"],
            experience=[
                ExperienceItem(
                    title="Backend Engineer",
                    company="Example Inc",
                    bullets=["Built Python APIs."],
                )
            ],
        )

        document_bytes = render_resume_docx(resume)
        document = Document(BytesIO(document_bytes))
        text = "\n".join(
            paragraph.text
            for paragraph in document.paragraphs
        )

        self.assertIn("Jane Doe", text)
        self.assertIn("SUMMARY", text)
        self.assertIn("Backend engineer experienced in APIs.", text)
        self.assertIn("Built Python APIs.", text)

    def test_rendered_pdf_is_valid_and_contains_resume_sections(self) -> None:
        resume = Resume(
            contact=ContactInfo(
                name="Jane Doe",
                email="jane@example.com",
            ),
            summary="Backend engineer experienced in APIs.",
            skills=["Python", "FastAPI"],
            experience=[
                ExperienceItem(
                    title="Backend Engineer",
                    company="Example Inc",
                    bullets=["Built Python APIs."],
                )
            ],
        )

        document = fitz.open(
            stream=render_resume_pdf(resume),
            filetype="pdf",
        )
        text = "\n".join(page.get_text() for page in document)
        document.close()

        self.assertIn("Jane Doe", text)
        self.assertIn("SUMMARY", text)
        self.assertIn("Backend engineer experienced in APIs.", text)
        self.assertIn("Built Python APIs.", text)

    def test_pdf_renderer_keeps_long_resumes_across_pages(self) -> None:
        bullets = [
            f"Delivered project milestone {index} with cross-team execution."
            for index in range(120)
        ]
        resume = Resume(
            contact=ContactInfo(name="Jane Doe"),
            experience=[
                ExperienceItem(
                    title="Program Manager",
                    bullets=bullets,
                )
            ],
        )

        document = fitz.open(
            stream=render_resume_pdf(resume),
            filetype="pdf",
        )
        text = "\n".join(page.get_text() for page in document)
        page_count = document.page_count
        document.close()

        self.assertGreater(page_count, 1)
        self.assertIn(bullets[0], text)
        self.assertIn(bullets[-1], text)


if __name__ == "__main__":
    unittest.main()

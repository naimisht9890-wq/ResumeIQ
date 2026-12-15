from io import BytesIO
from pathlib import Path
import fitz
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from jinja2 import Environment, FileSystemLoader

from app.models.schemas import Resume

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"
_JINJA_ENV = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)))


def render_resume_docx(resume: Resume, style: str = "ats_safe") -> bytes:
    """Render structured resume into an ATS-safe or styled DOCX document."""
    document = Document()
    section = document.sections[0]
    section.top_margin = Inches(0.5)
    section.bottom_margin = Inches(0.5)
    section.left_margin = Inches(0.6)
    section.right_margin = Inches(0.6)

    # Name Header
    name_p = document.add_paragraph()
    name_run = name_p.add_run(resume.contact.name or "Resume")
    name_run.font.size = Pt(16)
    name_run.font.bold = True
    if style == "visual":
        name_run.font.color.rgb = RGBColor(37, 99, 235)

    # Contact line
    contact_parts = [
        resume.contact.email,
        resume.contact.phone,
        resume.contact.location,
        resume.contact.linkedin,
    ]
    contact_str = " | ".join([p for p in contact_parts if p])
    if contact_str:
        cp = document.add_paragraph(contact_str)
        cp.paragraph_format.space_after = Pt(8)

    # Summary
    if resume.summary:
        _add_section_heading(document, "Summary", style)
        document.add_paragraph(resume.summary)

    # Skills
    if resume.skills:
        _add_section_heading(document, "Skills", style)
        document.add_paragraph(", ".join(resume.skills))

    # Experience
    if resume.experience:
        _add_section_heading(document, "Experience", style)
        for exp in resume.experience:
            header_text = f"{exp.title or ''} - {exp.company or ''}"
            dates = f"{exp.start_date or ''} - {exp.end_date or 'Present'}"
            exp_p = document.add_paragraph()
            r1 = exp_p.add_run(header_text)
            r1.bold = True
            if dates.strip(" -"):
                exp_p.add_run(f" ({dates})")
            for bullet in exp.bullets:
                bp = document.add_paragraph(bullet, style="List Bullet")
                bp.paragraph_format.space_after = Pt(2)

    # Projects
    if resume.projects:
        _add_section_heading(document, "Projects", style)
        for proj in resume.projects:
            pp = document.add_paragraph()
            r1 = pp.add_run(proj.name or "")
            r1.bold = True
            if proj.description:
                document.add_paragraph(proj.description)
            for bullet in proj.bullets:
                bp = document.add_paragraph(bullet, style="List Bullet")
                bp.paragraph_format.space_after = Pt(2)

    # Education
    if resume.education:
        _add_section_heading(document, "Education", style)
        for edu in resume.education:
            ep = document.add_paragraph()
            r1 = ep.add_run(f"{edu.degree or ''} | {edu.school or ''}")
            r1.bold = True
            dates = f"{edu.start_date or ''} - {edu.end_date or ''}"
            if dates.strip(" -"):
                ep.add_run(f" ({dates})")

    # Certifications
    if resume.certifications:
        _add_section_heading(document, "Certifications", style)
        for cert in resume.certifications:
            document.add_paragraph(cert, style="List Bullet")

    output = BytesIO()
    document.save(output)
    return output.getvalue()


def _add_section_heading(doc: Document, text: str, style: str = "ats_safe") -> None:
    h = doc.add_paragraph()
    run = h.add_run(text.upper())
    run.font.size = Pt(11)
    run.font.bold = True
    if style == "visual":
        run.font.color.rgb = RGBColor(30, 64, 175)
    h.paragraph_format.space_before = Pt(8)
    h.paragraph_format.space_after = Pt(2)


def render_resume_pdf(resume: Resume, style: str = "ats_safe") -> bytes:
    """Render structured resume into an ATS-safe or visual PDF document."""
    doc = fitz.open()
    page = doc.new_page()
    margin = 40
    y = margin

    def draw_text(
        text: str,
        size: float = 10,
        bold: bool = False,
        color: tuple[float, float, float] = (0.1, 0.1, 0.1),
        space_after: float = 6,
    ) -> None:
        nonlocal page, y
        if not text.strip():
            return
        font = "helv" if not bold else "hebo"
        font_metrics = fitz.Font(font)
        max_width = page.rect.width - margin * 2
        lines: list[str] = []
        current = ""
        for word in text.split():
            pieces = [word]
            if font_metrics.text_length(word, fontsize=size) > max_width:
                pieces = []
                piece = ""
                for char in word:
                    if piece and font_metrics.text_length(piece + char, fontsize=size) > max_width:
                        pieces.append(piece)
                        piece = char
                    else:
                        piece += char
                if piece:
                    pieces.append(piece)
            for piece in pieces:
                candidate = f"{current} {piece}".strip()
                if current and font_metrics.text_length(candidate, fontsize=size) > max_width:
                    lines.append(current)
                    current = piece
                else:
                    current = candidate
        if current:
            lines.append(current)
        line_height = size * 1.3
        for line in lines:
            if y + line_height > page.rect.height - margin:
                page = doc.new_page()
                y = margin
            page.insert_text((margin, y + size), line, fontsize=size, fontname=font, color=color)
            y += line_height
        y += space_after

    # Header
    name = resume.contact.name or "Candidate Resume"
    draw_text(name, size=16, bold=True, color=(0.1, 0.25, 0.7) if style == "visual" else (0, 0, 0), space_after=4)

    contact_parts = [p for p in [resume.contact.email, resume.contact.phone, resume.contact.location, resume.contact.linkedin] if p]
    if contact_parts:
        draw_text(" • ".join(contact_parts), size=9, color=(0.4, 0.4, 0.4), space_after=10)

    # Helper for sections
    def add_section(title: str):
        nonlocal y
        y += 4
        draw_text(title.upper(), size=11, bold=True, color=(0.12, 0.25, 0.69) if style == "visual" else (0, 0, 0), space_after=4)

    if resume.summary:
        add_section("Professional Summary")
        draw_text(resume.summary, size=9.5, space_after=8)

    if resume.skills:
        add_section("Skills")
        draw_text(", ".join(resume.skills), size=9.5, space_after=8)

    if resume.experience:
        add_section("Experience")
        for exp in resume.experience:
            header = f"{exp.title or ''} - {exp.company or ''} ({exp.start_date or ''} - {exp.end_date or 'Present'})"
            draw_text(header, size=9.5, bold=True, space_after=2)
            for bullet in exp.bullets:
                draw_text(f"  • {bullet}", size=9, space_after=2)
            y += 4

    if resume.projects:
        add_section("Projects")
        for proj in resume.projects:
            draw_text(proj.name or "Project", size=9.5, bold=True, space_after=2)
            if proj.description:
                draw_text(proj.description, size=9, space_after=2)
            for bullet in proj.bullets:
                draw_text(f"  • {bullet}", size=9, space_after=2)
            y += 4

    if resume.education:
        add_section("Education")
        for edu in resume.education:
            draw_text(f"{edu.degree or ''} - {edu.school or ''} ({edu.start_date or ''} - {edu.end_date or ''})", size=9.5, space_after=4)

    if resume.certifications:
        add_section("Certifications")
        for cert in resume.certifications:
            draw_text(f"  • {cert}", size=9, space_after=2)

    return doc.tobytes()


def render_cover_letter_docx(draft: str) -> bytes:
    document = Document()
    document.styles["Normal"].font.name = "Arial"
    document.styles["Normal"].font.size = Pt(11)
    for paragraph in draft.splitlines() or [draft]:
        document.add_paragraph(paragraph)
    output = BytesIO()
    document.save(output)
    return output.getvalue()


def render_cover_letter_pdf(draft: str) -> bytes:
    document = fitz.open()
    page = document.new_page()
    font = fitz.Font("helv")
    margin = 54
    max_width = page.rect.width - margin * 2
    y = margin + 12
    font_size = 11
    line_height = 16

    def new_page() -> None:
        nonlocal page, y
        page = document.new_page()
        y = margin + 12

    for paragraph in draft.splitlines() or [draft]:
        if not paragraph.strip():
            y += line_height
            if y > page.rect.height - margin:
                new_page()
            continue
        words = paragraph.split()
        lines: list[str] = []
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if current and font.text_length(candidate, fontsize=font_size) > max_width:
                lines.append(current)
                current = word
            else:
                current = candidate
        if current:
            lines.append(current)
        for line in lines:
            if y > page.rect.height - margin:
                new_page()
            page.insert_text((margin, y), line, fontsize=font_size, fontname="helv")
            y += line_height
        y += 7

    output = document.tobytes()
    document.close()
    return output

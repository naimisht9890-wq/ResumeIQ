from io import BytesIO
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from app.models.schemas import RenderResumeRequest
from app.rendering.render import render_resume_docx, render_resume_pdf
from app.services.auth import AuthenticatedUser, get_current_user

router = APIRouter()


class RenderingPipeline:
    def validate(self, request: RenderResumeRequest) -> None:
        if not request.resume:
            raise ValueError("Resume data is required for rendering.")

    def run(self, request: RenderResumeRequest) -> tuple[bytes, str, str]:
        self.validate(request)
        if request.format == "pdf":
            doc_bytes = render_resume_pdf(request.resume, style=request.style)
            return doc_bytes, "resume.pdf", "application/pdf"
        else:
            doc_bytes = render_resume_docx(request.resume, style=request.style)
            return (
                doc_bytes,
                "resume.docx",
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )


pipeline = RenderingPipeline()


@router.post("")
def render_resume_endpoint(
    request: RenderResumeRequest,
    _user: AuthenticatedUser = Depends(get_current_user),
) -> StreamingResponse:
    try:
        doc_bytes, filename, media_type = pipeline.run(request)
        return StreamingResponse(
            BytesIO(doc_bytes),
            media_type=media_type,
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

from io import BytesIO

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status,
)
from fastapi.responses import StreamingResponse

from app.models.schemas import (
    ATSScoreRequest,
    AuthCredentials,
    AuthTokenResult,
    AuthUserResult,
    CoverLetterRequest,
    CreateJobRequest,
    JobDescription,
    JobDescriptionRequest,
    JobStatusResult,
    RenderResumeRequest,
    RenderCoverLetterRequest,
    Resume,
    SkillGapAnalysisRequest,
    SkillGapAnalysisResult,
    StrengthsWeaknessesRequest,
    StrengthsWeaknessesResult,
    TailorResumeRequest,
)
from app.services.auth import (
    ACCESS_TOKEN_TTL_SECONDS,
    AuthenticatedUser,
    DuplicateAccountError,
    authenticate_user,
    create_access_token,
    delete_user_account,
    get_current_user,
    register_user,
)
from app.services.job_store import create_job, delete_job, get_job
from app.services.resume_extraction import (
    MAX_RESUME_SIZE_BYTES,
    RESUME_SIZE_LIMIT_MESSAGE,
    ResumeTooLargeError,
    detect_resume_layout_flags,
)
from app.services.skill_gap_analysis import analyze_skill_gap
from app.services.job_description_parser import (
    parse_job_description_text,
)
from app.services.resume_extraction import extract_resume_text
from app.services.resume_parser import parse_resume_text
from app.pipelines.rendering import pipeline as rendering_pipeline
from app.rendering.render import render_cover_letter_docx, render_cover_letter_pdf

api_router = APIRouter()


@api_router.post(
    "/v1/auth/register",
    response_model=AuthTokenResult,
    status_code=status.HTTP_201_CREATED,
)
def register(request: AuthCredentials) -> AuthTokenResult:
    try:
        user = register_user(request.email, request.password)
    except DuplicateAccountError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error
    return _create_auth_response(user)


@api_router.post("/v1/auth/login", response_model=AuthTokenResult)
def login(request: AuthCredentials) -> AuthTokenResult:
    try:
        user = authenticate_user(request.email, request.password)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email or password is incorrect.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error
    return _create_auth_response(user)


def _create_auth_response(user: AuthenticatedUser) -> AuthTokenResult:
    return AuthTokenResult(
        access_token=create_access_token(user),
        expires_in=ACCESS_TOKEN_TTL_SECONDS,
        user=AuthUserResult(user_id=user.user_id, email=user.email),
    )


@api_router.get("/v1/auth/me", response_model=AuthUserResult)
def current_account(
    user: AuthenticatedUser = Depends(get_current_user),
) -> AuthUserResult:
    return AuthUserResult(user_id=user.user_id, email=user.email)


@api_router.delete("/v1/auth/account", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(
    user: AuthenticatedUser = Depends(get_current_user),
) -> None:
    delete_user_account(user.user_id)


@api_router.get("/health")
def health_check() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "ResumeIQ",
    }


@api_router.post("/v1/resumes", response_model=Resume)
async def upload_resume(
    file: UploadFile = File(...),
    _user: AuthenticatedUser = Depends(get_current_user),
) -> Resume:
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="The uploaded file must have a filename.",
        )

    file_bytes = await file.read(MAX_RESUME_SIZE_BYTES + 1)
    if len(file_bytes) > MAX_RESUME_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=RESUME_SIZE_LIMIT_MESSAGE,
        )

    try:
        extracted_text = extract_resume_text(
            filename=file.filename,
            file_bytes=file_bytes,
        )

        resume = parse_resume_text(extracted_text)
        _append_resume_layout_flags(
            resume,
            detect_resume_layout_flags(file.filename, file_bytes),
        )

    except ResumeTooLargeError as error:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=str(error),
        ) from error
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error

    return resume


def _append_resume_layout_flags(
    resume: Resume,
    detected_flags: list[str],
) -> None:
    resume.red_flags = list(dict.fromkeys(resume.red_flags + detected_flags))


@api_router.post(
    "/v1/job-descriptions",
    response_model=JobDescription,
)
def upload_job_description(
    request: JobDescriptionRequest,
    _user: AuthenticatedUser = Depends(get_current_user),
) -> JobDescription:
    try:
        return parse_job_description_text(request.text)
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error

@api_router.post(
    "/v1/ats-score",
    response_model=JobStatusResult,
    status_code=status.HTTP_202_ACCEPTED,
)
def ats_score(
    request: ATSScoreRequest,
    _user: AuthenticatedUser = Depends(get_current_user),
) -> JobStatusResult:
    return _enqueue_feature_job("ats_scoring", request, _user)

@api_router.post(
    "/v1/analysis/skill-gap",
    response_model=SkillGapAnalysisResult,
)
def skill_gap_analysis(
    request: SkillGapAnalysisRequest,
    _user: AuthenticatedUser = Depends(get_current_user),
) -> SkillGapAnalysisResult:
    return analyze_skill_gap(request)

@api_router.post(
    "/v1/analysis/strengths-weaknesses",
    response_model=JobStatusResult,
    status_code=status.HTTP_202_ACCEPTED,
)
def strengths_and_weaknesses(
    request: StrengthsWeaknessesRequest,
    _user: AuthenticatedUser = Depends(get_current_user),
) -> JobStatusResult:
    return _enqueue_feature_job("strengths_weaknesses", request, _user)

@api_router.post(
    "/v1/resumes/tailor",
    response_model=JobStatusResult,
    status_code=status.HTTP_202_ACCEPTED,
)
def tailor_resume_endpoint(
    request: TailorResumeRequest,
    _user: AuthenticatedUser = Depends(get_current_user),
) -> JobStatusResult:
    return _enqueue_feature_job("tailoring", request, _user)


@api_router.post("/v1/resumes/render")
def render_resume(
    request: RenderResumeRequest,
    _user: AuthenticatedUser = Depends(get_current_user),
) -> StreamingResponse:
    document_bytes, filename, media_type = rendering_pipeline.run(request)

    return StreamingResponse(
        BytesIO(document_bytes),
        media_type=media_type,
        headers={
            "Content-Disposition": (
                f'attachment; filename="{filename}"'
            ),
        },
    )


@api_router.post("/v1/cover-letters/render")
def render_cover_letter(
    request: RenderCoverLetterRequest,
    _user: AuthenticatedUser = Depends(get_current_user),
) -> StreamingResponse:
    if request.format == "pdf":
        document_bytes = render_cover_letter_pdf(request.draft)
        filename = "cover-letter.pdf"
        media_type = "application/pdf"
    else:
        document_bytes = render_cover_letter_docx(request.draft)
        filename = "cover-letter.docx"
        media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    return StreamingResponse(
        BytesIO(document_bytes),
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@api_router.post(
    "/v1/cover-letters",
    response_model=JobStatusResult,
    status_code=status.HTTP_202_ACCEPTED,
)
def create_cover_letter(
    request: CoverLetterRequest,
    _user: AuthenticatedUser = Depends(get_current_user),
) -> JobStatusResult:
    return _enqueue_feature_job("cover_letter", request, _user)


def _enqueue_feature_job(
    operation: str,
    request,
    user: AuthenticatedUser,
) -> JobStatusResult:
    payload = (
        request.model_dump(mode="json")
        if hasattr(request, "model_dump")
        else request.dict()
    )
    try:
        return create_job(CreateJobRequest(operation=operation, payload=payload), user.user_id)
    except (ResumeTooLargeError, ValueError) as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@api_router.post(
    "/v1/jobs",
    response_model=JobStatusResult,
    status_code=status.HTTP_202_ACCEPTED,
)
def create_background_job(
    request: CreateJobRequest,
    user: AuthenticatedUser = Depends(get_current_user),
) -> JobStatusResult:
    try:
        return create_job(request, user.user_id)
    except ResumeTooLargeError as error:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=str(error),
        ) from error
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error


@api_router.get(
    "/v1/jobs/{job_id}",
    response_model=JobStatusResult,
)
def get_background_job(
    job_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> JobStatusResult:
    try:
        return get_job(job_id, user.user_id)
    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error),
        ) from error


@api_router.delete("/v1/jobs/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_background_job(
    job_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> None:
    try:
        delete_job(job_id, user.user_id)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error

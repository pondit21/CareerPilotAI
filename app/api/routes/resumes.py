import asyncio
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.config import settings
from app.core.database import get_db_session
from app.models import Resume, User
from app.schemas import ResumeRead

router = APIRouter(prefix="/resumes", tags=["Resumes"])
ALLOWED_EXTENSIONS = {".pdf", ".docx"}
CONTENT_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


@router.post("", response_model=ResumeRead, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> Resume:
    if user.role != "candidate":
        raise HTTPException(status_code=403, detail="Candidate account required")
    original_filename = Path(file.filename or "resume").name
    extension = Path(original_filename).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=415, detail="Upload a PDF or DOCX resume")

    content = await file.read(settings.max_resume_size_bytes + 1)
    if len(content) > settings.max_resume_size_bytes:
        raise HTTPException(status_code=413, detail="Resume must be 5 MB or smaller")
    if not content:
        raise HTTPException(status_code=400, detail="The uploaded file is empty")
    if extension == ".pdf" and not content.startswith(b"%PDF-"):
        raise HTTPException(status_code=415, detail="The file does not look like a PDF")
    if extension == ".docx" and not content.startswith(b"PK\x03\x04"):
        raise HTTPException(status_code=415, detail="The file does not look like a DOCX")

    resume_id = uuid4()
    relative_path = Path("resumes") / str(user.id) / f"{resume_id}{extension}"
    absolute_path = settings.upload_dir / relative_path
    await asyncio.to_thread(absolute_path.parent.mkdir, parents=True, exist_ok=True)
    await asyncio.to_thread(absolute_path.write_bytes, content)

    resume = Resume(
        id=resume_id,
        user_id=user.id,
        original_filename=original_filename[:255],
        storage_path=str(relative_path),
        content_type=CONTENT_TYPES[extension],
    )
    session.add(resume)
    try:
        await session.commit()
    except Exception:
        await session.rollback()
        await asyncio.to_thread(absolute_path.unlink, missing_ok=True)
        raise
    await session.refresh(resume)
    return resume


@router.get("/me", response_model=list[ResumeRead])
async def list_my_resumes(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> list[Resume]:
    result = await session.scalars(
        select(Resume)
        .where(Resume.user_id == user.id)
        .order_by(Resume.uploaded_at.desc())
    )
    return list(result.all())


@router.get("/{resume_id}/download")
async def download_resume(
    resume_id: UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> FileResponse:
    resume = await session.scalar(
        select(Resume).where(Resume.id == resume_id, Resume.user_id == user.id)
    )
    if resume is None:
        raise HTTPException(status_code=404, detail="Resume not found")
    root = settings.upload_dir.resolve()
    file_path = (root / resume.storage_path).resolve()
    if not file_path.is_relative_to(root) or not file_path.is_file():
        raise HTTPException(status_code=404, detail="Resume file not found")
    return FileResponse(
        path=file_path,
        media_type=resume.content_type,
        filename=resume.original_filename,
    )

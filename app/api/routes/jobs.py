from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db_session
from app.models import Application, Job, User
from app.schemas import (
    ApplicationRead,
    ApplicationStatusUpdate,
    JobCreate,
    JobMatchRead,
    JobRead,
    JobUpdate,
    RecruiterApplicationRead,
)

router = APIRouter(tags=["Jobs"])


@router.post("/jobs", response_model=JobRead, status_code=status.HTTP_201_CREATED)
async def create_job(
    data: JobCreate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> Job:
    if user.role != "recruiter":
        raise HTTPException(status_code=403, detail="Recruiter account required")
    job = Job(recruiter_id=user.id, **data.model_dump())
    session.add(job)
    await session.commit()
    await session.refresh(job)
    return job


@router.get("/jobs", response_model=list[JobRead])
async def list_jobs(
    search: str | None = Query(default=None, max_length=100),
    location: str | None = Query(default=None, max_length=120),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_db_session),
) -> list[Job]:
    statement = select(Job).where(Job.is_active.is_(True))
    if search:
        pattern = f"%{search.strip()}%"
        statement = statement.where(
            Job.title.ilike(pattern)
            | Job.company.ilike(pattern)
            | Job.description.ilike(pattern)
        )
    if location:
        statement = statement.where(Job.location.ilike(f"%{location.strip()}%"))
    result = await session.scalars(
        statement.order_by(Job.created_at.desc()).offset(offset).limit(limit)
    )
    return list(result.all())


@router.get("/jobs/mine", response_model=list[JobRead])
async def list_my_jobs(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> list[Job]:
    if user.role != "recruiter":
        raise HTTPException(status_code=403, detail="Recruiter account required")
    result = await session.scalars(
        select(Job)
        .where(Job.recruiter_id == user.id)
        .order_by(Job.created_at.desc())
    )
    return list(result.all())


@router.get("/jobs/{job_id}", response_model=JobRead)
async def read_job(
    job_id: UUID,
    session: AsyncSession = Depends(get_db_session),
) -> Job:
    job = await session.scalar(
        select(Job).where(Job.id == job_id, Job.is_active.is_(True))
    )
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.patch("/jobs/{job_id}", response_model=JobRead)
async def update_job(
    job_id: UUID,
    data: JobUpdate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> Job:
    if user.role != "recruiter":
        raise HTTPException(status_code=403, detail="Recruiter account required")
    job = await session.scalar(
        select(Job).where(Job.id == job_id, Job.recruiter_id == user.id)
    )
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    for field, value in data.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(job, field, value)
    await session.commit()
    await session.refresh(job)
    return job


@router.delete("/jobs/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
async def close_job(
    job_id: UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> None:
    if user.role != "recruiter":
        raise HTTPException(status_code=403, detail="Recruiter account required")
    job = await session.scalar(
        select(Job).where(Job.id == job_id, Job.recruiter_id == user.id)
    )
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    job.is_active = False
    await session.commit()


@router.get("/jobs/{job_id}/match", response_model=JobMatchRead)
async def match_job(
    job_id: UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> JobMatchRead:
    job = await session.scalar(
        select(Job).where(Job.id == job_id, Job.is_active.is_(True))
    )
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    candidate_skills = {skill.strip().casefold() for skill in user.skills if skill.strip()}
    matched = [skill for skill in job.required_skills if skill.strip().casefold() in candidate_skills]
    missing = [skill for skill in job.required_skills if skill.strip().casefold() not in candidate_skills]
    score = round((len(matched) / len(job.required_skills)) * 100) if job.required_skills else 0
    explanation = (
        f"Matched {len(matched)} of {len(job.required_skills)} listed skills."
        if job.required_skills
        else "The recruiter has not listed required skills, so a match score is unavailable."
    )
    return JobMatchRead(
        job_id=job.id,
        score=score,
        matched_skills=matched,
        missing_skills=missing,
        explanation=explanation,
    )


@router.post(
    "/jobs/{job_id}/applications",
    response_model=ApplicationRead,
    status_code=status.HTTP_201_CREATED,
)
async def apply_to_job(
    job_id: UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> Application:
    if user.role != "candidate":
        raise HTTPException(status_code=403, detail="Candidate account required")
    job = await session.scalar(
        select(Job).where(Job.id == job_id, Job.is_active.is_(True))
    )
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    existing = await session.scalar(
        select(Application).where(
            Application.job_id == job_id,
            Application.candidate_id == user.id,
        )
    )
    if existing is not None:
        raise HTTPException(status_code=409, detail="You already applied to this job")
    application = Application(candidate_id=user.id, job_id=job_id)
    session.add(application)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status_code=409, detail="You already applied to this job")
    await session.refresh(application)
    return application


@router.get("/applications/me", response_model=list[ApplicationRead])
async def list_my_applications(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> list[Application]:
    result = await session.scalars(
        select(Application)
        .where(Application.candidate_id == user.id)
        .order_by(Application.applied_at.desc())
    )
    return list(result.all())


@router.get(
    "/jobs/{job_id}/applications",
    response_model=list[RecruiterApplicationRead],
)
async def list_job_applications(
    job_id: UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> list[Application]:
    if user.role != "recruiter":
        raise HTTPException(status_code=403, detail="Recruiter account required")
    job = await session.scalar(
        select(Job).where(Job.id == job_id, Job.recruiter_id == user.id)
    )
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    result = await session.scalars(
        select(Application)
        .where(Application.job_id == job_id)
        .order_by(Application.applied_at.desc())
    )
    return list(result.all())


@router.patch("/applications/{application_id}/status", response_model=ApplicationRead)
async def update_application_status(
    application_id: UUID,
    data: ApplicationStatusUpdate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> Application:
    if user.role != "recruiter":
        raise HTTPException(status_code=403, detail="Recruiter account required")
    application = await session.scalar(
        select(Application)
        .join(Job, Job.id == Application.job_id)
        .where(Application.id == application_id, Job.recruiter_id == user.id)
    )
    if application is None:
        raise HTTPException(status_code=404, detail="Application not found")
    application.status = data.status
    await session.commit()
    await session.refresh(application)
    return application

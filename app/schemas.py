from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=150)
    password: str = Field(min_length=8, max_length=128)
    role: Literal["candidate", "recruiter"] = "candidate"
    recruiter_invite_code: str | None = None


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    location: str | None = Field(default=None, max_length=120)
    skills: list[str] | None = None
    experience_years: int | None = Field(default=None, ge=0, le=80)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    full_name: str
    role: str
    location: str | None
    skills: list[str]
    experience_years: int
    is_active: bool


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenRead(BaseModel):
    access_token: str
    token_type: str = "bearer"


class JobCreate(BaseModel):
    title: str = Field(min_length=3, max_length=180)
    company: str = Field(min_length=2, max_length=180)
    location: str = Field(default="Bangladesh", max_length=120)
    employment_type: str = Field(default="full-time", max_length=40)
    description: str = Field(min_length=20)
    required_skills: list[str] = Field(default_factory=list, max_length=100)


class JobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    recruiter_id: UUID
    title: str
    company: str
    location: str
    employment_type: str
    description: str
    required_skills: list[str]
    is_active: bool
    created_at: datetime


class JobUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=180)
    company: str | None = Field(default=None, min_length=2, max_length=180)
    location: str | None = Field(default=None, max_length=120)
    employment_type: str | None = Field(default=None, max_length=40)
    description: str | None = Field(default=None, min_length=20)
    required_skills: list[str] | None = Field(default=None, max_length=100)


class ApplicationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    job_id: UUID
    status: str
    applied_at: datetime


class RecruiterApplicationRead(ApplicationRead):
    candidate_id: UUID


class ApplicationStatusUpdate(BaseModel):
    status: str = Field(pattern="^(shortlisted|interview|offer|rejected)$")


class ResumeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    original_filename: str
    content_type: str
    uploaded_at: datetime


class JobMatchRead(BaseModel):
    job_id: UUID
    score: int
    matched_skills: list[str]
    missing_skills: list[str]
    explanation: str

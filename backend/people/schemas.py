from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

Score = Annotated[int, Field(strict=True, ge=1, le=5)]
Comment = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
ProviderName = Literal["ollama", "groq"]


class Login(BaseModel):
    user_id: Annotated[str, StringConstraints(max_length=16)]


class ReviewDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    output_quality: Score
    attendance: Score
    teamwork: Score
    comment: Comment


class CoachingRequest(ReviewDraft):
    provider: ProviderName | None = None
    model: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)] | None = None


class ReviewCreate(ReviewDraft):
    employee_id: Annotated[str, StringConstraints(pattern=r"^emp-[0-9]{2}$")]
    month: date

    @field_validator("month")
    @classmethod
    def first_of_month(cls, value: date) -> date:
        if value.day != 1:
            raise ValueError("Use the first day of the review month.")
        return value


class Review(ReviewCreate):
    model_config = ConfigDict(extra="ignore")

    id: UUID
    manager_id: str
    created_at: datetime


class Coaching(BaseModel):
    model_config = ConfigDict(extra="forbid")

    focus: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=350)]
    follow_up_question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=350)]
    suggested_comment: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class ProvidersResponse(BaseModel):
    ollama_online: bool
    ollama_models: list[str]
    default_provider: ProviderName
    default_ollama_model: str
    cloud_models: list[str]

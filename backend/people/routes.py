from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from . import coaching, ollama, store
from .auth import Employee, Manager, issue
from .config import is_vercel, llm_provider, ollama_model
from .schemas import Coaching, CoachingRequest, Login, ProvidersResponse, Review, ReviewCreate, ReviewDraft
from .users import EMPLOYEES, USERS

router = APIRouter()


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/v1/providers", response_model=ProvidersResponse)
async def providers():
    if is_vercel():
        return ProvidersResponse(
            ollama_online=False,
            ollama_models=[],
            default_provider="groq",
            default_ollama_model=ollama_model(),
            cloud_models=list(coaching.MODELS),
        )
    online, models = await ollama.discover()
    default = "ollama" if online and models and llm_provider() != "groq" else "groq"
    return ProvidersResponse(
        ollama_online=online,
        ollama_models=models,
        default_provider=default,
        default_ollama_model=ollama_model(),
        cloud_models=list(coaching.MODELS),
    )


@router.get("/v1/demo/users")
def users():
    return list(USERS.values())


@router.post("/v1/demo/login")
def login(payload: Login):
    user = USERS.get(payload.user_id)
    if not user:
        raise HTTPException(404, "Demo identity not found.")
    return {"user": user, "token": issue(user)}


@router.get("/v1/team")
def team(_: Manager):
    return EMPLOYEES


@router.post("/v1/reviews", response_model=Review, status_code=201)
async def create_review(payload: ReviewCreate, user: Manager):
    target = USERS.get(payload.employee_id)
    if not target or target.role != "employee":
        raise HTTPException(404, "Employee not found.")
    if payload.month > datetime.now(UTC).date().replace(day=1):
        raise HTTPException(422, "The review month cannot be in the future.")
    return await store.insert(payload, user.id)


@router.get("/v1/reviews/me", response_model=list[Review])
async def my_reviews(user: Employee):
    return await store.timeline(user.id)


@router.post("/v1/coaching", response_model=Coaching)
async def get_coaching(payload: CoachingRequest, _: Manager):
    draft = ReviewDraft(
        output_quality=payload.output_quality,
        attendance=payload.attendance,
        teamwork=payload.teamwork,
        comment=payload.comment,
    )
    return await coaching.suggest(draft, provider=payload.provider, model=payload.model)


@router.post("/v1/coaching/stream")
async def stream_coaching(payload: CoachingRequest, _: Manager):
    draft = ReviewDraft(
        output_quality=payload.output_quality,
        attendance=payload.attendance,
        teamwork=payload.teamwork,
        comment=payload.comment,
    )
    return StreamingResponse(
        coaching.stream_suggest(draft, provider=payload.provider, model=payload.model),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )

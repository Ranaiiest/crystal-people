import httpx
from fastapi import HTTPException
from pydantic import ValidationError

from .config import required
from .schemas import Review, ReviewCreate

COLUMNS = "id,employee_id,manager_id,month,output_quality,attendance,teamwork,comment,created_at"


async def request(method: str, **kwargs) -> list[Review]:
    url = required("SUPABASE_URL").rstrip("/") + "/rest/v1/reviews"
    key = required("SUPABASE_SECRET_KEY")
    headers = {"apikey": key, "Prefer": "return=representation"}
    if key.startswith("eyJ"):
        headers["Authorization"] = f"Bearer {key}"
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            response = await client.request(method, url, headers=headers, **kwargs)
        if method == "POST" and response.status_code == 409 and response.json().get("code") == "23505":
            raise HTTPException(409, "This employee already has a review for that month.")
        response.raise_for_status()
        return [Review.model_validate(row) for row in response.json()]
    except (httpx.HTTPError, ValueError, TypeError, ValidationError):
        raise HTTPException(502, "The review database is unavailable. Try again shortly.") from None


async def insert(draft: ReviewCreate, manager_id: str) -> Review:
    rows = await request(
        "POST", params={"select": COLUMNS}, json={**draft.model_dump(mode="json"), "manager_id": manager_id}
    )
    if len(rows) != 1:
        raise HTTPException(502, "The database did not confirm the review. Refresh before retrying.")
    return rows[0]


async def timeline(employee_id: str) -> list[Review]:
    return await request(
        "GET",
        params={"select": COLUMNS, "employee_id": f"eq.{employee_id}", "order": "month.desc"},
    )

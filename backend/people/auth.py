from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from itsdangerous import BadSignature, URLSafeTimedSerializer

from .config import required
from .users import Person, USERS

bearer = HTTPBearer(auto_error=False)


def serializer() -> URLSafeTimedSerializer:
    secret = required("DEMO_SESSION_SECRET")
    if len(secret) < 32:
        raise HTTPException(503, "The demo session secret must be at least 32 characters.")
    return URLSafeTimedSerializer(secret, salt="crystal-people-demo-v1")


def issue(user: Person) -> str:
    return serializer().dumps(user.id)


def current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> Person:
    if credentials is None:
        raise HTTPException(401, "Choose a demo identity first.")
    try:
        user_id = serializer().loads(credentials.credentials, max_age=8 * 3600)
        return USERS[user_id]
    except (BadSignature, KeyError, TypeError):
        raise HTTPException(401, "Your demo session is invalid or expired. Sign in again.") from None


SignedIn = Annotated[Person, Depends(current_user)]


def manager(user: SignedIn) -> Person:
    if user.role != "manager":
        raise HTTPException(403, "This action is available to managers only.")
    return user


def employee(user: SignedIn) -> Person:
    if user.role != "employee":
        raise HTTPException(403, "Sign in as an employee to view their timeline.")
    return user


Manager = Annotated[Person, Depends(manager)]
Employee = Annotated[Person, Depends(employee)]

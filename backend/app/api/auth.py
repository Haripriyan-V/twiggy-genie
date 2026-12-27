from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.auth.service import (
    bearer_scheme,
    get_current_user,
    login_user,
    logout_token,
    signup_user,
    update_user_profile,
)
from app.commerce.service import clear_user_preferences, get_user_preferences_summary
from app.core.rate_limit import rate_limit_dependency
from app.database.session import get_db
from app.models.models import User
from app.schemas.schemas import (
    AuthTokenResponse,
    LoginRequest,
    ProfileUpdateRequest,
    SignupRequest,
    UserOut,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/signup", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
def signup(
    payload: SignupRequest,
    db: Session = Depends(get_db),
    _: None = Depends(rate_limit_dependency(30)),
) -> AuthTokenResponse:
    return signup_user(db, payload)


@router.post("/login", response_model=AuthTokenResponse)
def login(
    payload: LoginRequest,
    db: Session = Depends(get_db),
    _: None = Depends(rate_limit_dependency(60)),
) -> AuthTokenResponse:
    return login_user(db, payload)


@router.post("/logout")
def logout(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> dict:
    if credentials and credentials.credentials:
        logout_token(db, credentials.credentials)
    return {"message": "Logged out successfully."}


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(current_user)


@router.put("/profile", response_model=UserOut)
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserOut:
    updated = update_user_profile(db, current_user, payload)
    return UserOut.model_validate(updated)


@router.get("/preferences")
def get_preferences(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return get_user_preferences_summary(db, current_user)


@router.delete("/preferences")
def delete_preferences(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return clear_user_preferences(db, current_user)

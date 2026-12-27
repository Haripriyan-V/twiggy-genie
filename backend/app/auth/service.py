from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.commerce.geo import geocode_address, get_city_centroid
from app.core.security import create_access_token, decode_access_token, hash_password, verify_password
from app.database.session import get_db
from app.models.models import RevokedToken, User, UserPreference
from app.schemas.schemas import (
    AuthTokenResponse,
    EvalTokenRequest,
    EvalTokenResponse,
    LoginRequest,
    ProfileUpdateRequest,
    SignupRequest,
    UserOut,
)

bearer_scheme = HTTPBearer(auto_error=False)


def _resolve_coordinates(
    address: Optional[str],
    city: str,
    lat: Optional[float],
    lng: Optional[float],
    *,
    fallback_to_city_centroid: bool = False,
) -> tuple[Optional[float], Optional[float]]:
    if lat is not None and lng is not None:
        return float(lat), float(lng)
    if address:
        coords = geocode_address(address, city)
        if coords:
            return coords
    if fallback_to_city_centroid:
        coords = get_city_centroid(city)
        if coords:
            return coords
    return None, None


def get_user_from_token(db: Session, token: str) -> User:
    try:
        payload = decode_access_token(token)
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = payload.get("sub")
    jti = payload.get("jti")
    if not user_id or not jti:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    revoked = db.get(RevokedToken, jti)
    if revoked is not None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return get_user_from_token(db, credentials.credentials)


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Optional[User]:
    if credentials is None or credentials.scheme.lower() != "bearer":
        return None
    try:
        return get_user_from_token(db, credentials.credentials)
    except HTTPException:
        return None


def signup_user(db: Session, payload: SignupRequest) -> AuthTokenResponse:
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    lat, lng = _resolve_coordinates(
        payload.delivery_address,
        payload.city,
        payload.lat,
        payload.lng,
        fallback_to_city_centroid=False,
    )

    user = User(
        full_name=payload.full_name.strip(),
        email=payload.email.lower().strip(),
        hashed_password=hash_password(payload.password),
        delivery_address=payload.delivery_address.strip() if payload.delivery_address else None,
        city=payload.city.strip(),
        lat=lat,
        lng=lng,
        diet=payload.diet,
        allergens=payload.allergens,
        default_budget=payload.default_budget,
        is_eval_user=False,
    )
    db.add(user)
    db.flush()
    db.add(UserPreference(user_id=user.id))
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, email=user.email)
    return AuthTokenResponse(access_token=token, user=UserOut.model_validate(user))


def login_user(db: Session, payload: LoginRequest) -> AuthTokenResponse:
    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    token = create_access_token(user.id, email=user.email)
    return AuthTokenResponse(access_token=token, user=UserOut.model_validate(user))


def logout_token(db: Session, token: str) -> None:
    try:
        payload = decode_access_token(token)
    except jwt.PyJWTError:
        return
    jti = payload.get("jti")
    exp = payload.get("exp")
    if not jti:
        return
    if db.get(RevokedToken, jti) is None:
        expires_at = (
            datetime.fromtimestamp(exp, tz=timezone.utc)
            if exp
            else datetime.now(timezone.utc)
        )
        db.add(RevokedToken(jti=jti, expires_at=expires_at))
        db.commit()


def update_user_profile(db: Session, user: User, payload: ProfileUpdateRequest) -> User:
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.city is not None:
        user.city = payload.city.strip()
    if payload.delivery_address is not None:
        user.delivery_address = payload.delivery_address.strip() or None
    if payload.lat is not None and payload.lng is not None:
        user.lat = float(payload.lat)
        user.lng = float(payload.lng)
    elif payload.delivery_address is not None and payload.lat is None and payload.lng is None:
        if user.delivery_address:
            coords = geocode_address(user.delivery_address, user.city)
            if coords:
                user.lat, user.lng = coords
        else:
            user.lat = None
            user.lng = None
    if payload.diet is not None:
        user.diet = payload.diet
    if payload.allergens is not None:
        user.allergens = payload.allergens
    if payload.default_budget is not None:
        user.default_budget = float(payload.default_budget)

    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def create_eval_token(db: Session, payload: EvalTokenRequest) -> EvalTokenResponse:
    """Create a fresh isolated evaluation user for automated eval & MCP tests."""
    p = payload.profile
    unique_suffix = uuid.uuid4().hex[:12]
    email = f"eval_{unique_suffix}@eval.twiggygenie.local"
    lat, lng = _resolve_coordinates(
        p.delivery_address,
        p.city,
        p.lat,
        p.lng,
        fallback_to_city_centroid=True,
    )
    address = p.delivery_address or f"City Center, {p.city}"

    user = User(
        full_name=f"Eval User {unique_suffix}",
        email=email,
        hashed_password=hash_password(uuid.uuid4().hex),
        delivery_address=address,
        city=p.city.strip(),
        lat=lat,
        lng=lng,
        diet=p.diet,
        allergens=p.allergens,
        default_budget=p.budget,
        is_eval_user=True,
    )
    db.add(user)
    db.flush()
    db.add(UserPreference(user_id=user.id))
    db.commit()
    db.refresh(user)

    token = create_access_token(
        user.id,
        email=user.email,
        extra_claims={"eval": True},
    )
    return EvalTokenResponse(token=token)

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.service import create_eval_token
from app.core.rate_limit import rate_limit_dependency
from app.database.session import get_db
from app.schemas.schemas import EvalTokenRequest, EvalTokenResponse

router = APIRouter(prefix="/eval", tags=["Evaluation"])


@router.post("/token", response_model=EvalTokenResponse)
def issue_eval_token(
    payload: EvalTokenRequest,
    db: Session = Depends(get_db),
    _: None = Depends(rate_limit_dependency(120)),
) -> EvalTokenResponse:
    return create_eval_token(db, payload)

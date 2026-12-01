from fastapi import APIRouter, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.dependencies import Db, unauthorized
from app.models import User
from app.schemas import Credentials, Token, UserRead
from app.security import DUMMY_HASH, issue_token, password_hash, verify_password

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserRead, status_code=201)
def register(credentials: Credentials, db: Db):
    user = User(email=credentials.email.lower(), password_hash=password_hash(credentials.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        if db.scalar(select(User.id).where(User.email == user.email)) is not None:
            raise HTTPException(409, "Email already registered.") from None
        raise
    return user


@router.post("/login", response_model=Token)
def login(credentials: Credentials, request: Request, db: Db):
    user = db.scalar(select(User).where(User.email == credentials.email.lower()))
    match = verify_password(credentials.password, user.password_hash if user else DUMMY_HASH)
    if user is None or not match:
        raise unauthorized("Invalid email or password.")
    return Token(access_token=issue_token(user.id, request.app.state.settings.jwt_secret))

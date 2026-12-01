from collections.abc import Iterator
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.models import User
from app.security import token_user_id

bearer = HTTPBearer(auto_error=False)


def get_db(request: Request) -> Iterator[Session]:
    with request.app.state.sessions() as db:
        yield db


Db = Annotated[Session, Depends(get_db)]


def unauthorized(detail: str) -> HTTPException:
    return HTTPException(401, detail, headers={"WWW-Authenticate": "Bearer"})


def get_current_user(
    request: Request,
    db: Db,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> User:
    if credentials is None:
        raise unauthorized("A bearer token is required.")
    try:
        user_id = token_user_id(credentials.credentials, request.app.state.settings.jwt_secret)
    except (jwt.InvalidTokenError, ValueError):
        raise unauthorized("Invalid or expired bearer token.") from None
    user = db.get(User, user_id)
    if user is None:
        raise unauthorized("Invalid or expired bearer token.")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]

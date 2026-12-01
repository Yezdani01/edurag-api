from fastapi import APIRouter

from app.dependencies import CurrentUser
from app.schemas import UserRead

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserRead)
def me(user: CurrentUser):
    return user

from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_serializer

Password = Annotated[str, StringConstraints(min_length=12, max_length=128)]
Question = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=1000)]


class Credentials(BaseModel):
    email: EmailStr
    password: Password


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr


class Token(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class Ask(BaseModel):
    question: Question


class Source(BaseModel):
    id: str
    title: str
    section: str
    excerpt: str


class ChatRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    question: str
    answer: str
    sources: list[Source]
    status: Literal["answered", "insufficient_context"]
    mode: Literal["demo", "groq"]
    created_at: datetime

    @field_serializer("created_at")
    def serialize_created_at(self, value: datetime) -> str:
        return value.replace(tzinfo=timezone.utc).isoformat()

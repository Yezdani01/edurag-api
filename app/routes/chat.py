from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, Request, Response
from sqlalchemy import delete, select

from app.dependencies import CurrentUser, Db
from app.models import Chat, UsageLog
from app.schemas import Ask, ChatRead
from app.services.llm import GenerationError, Usage

router = APIRouter(prefix="/chat", tags=["Chat"])


def usage_record(user_id: int, status: str, usage: Usage) -> UsageLog:
    return UsageLog(
        user_id=user_id, model=usage.model, status=status,
        input_tokens=usage.input_tokens, output_tokens=usage.output_tokens,
        estimated_cost_usd=usage.estimated_cost_usd,
    )


@router.post("/ask", response_model=ChatRead, status_code=201)
def ask(payload: Ask, user: CurrentUser, request: Request, db: Db):
    user_id = user.id
    db.rollback()
    try:
        result = request.app.state.rag.ask(payload.question)
    except GenerationError as exc:
        if exc.usage is not None:
            db.add(usage_record(user_id, exc.status, exc.usage))
            db.commit()
        raise HTTPException(exc.status_code, exc.detail) from None

    chat = Chat(
        user_id=user_id, question=payload.question, answer=result.answer,
        sources=[source.model_dump() for source in result.sources],
        status=result.status, mode=request.app.state.settings.mode,
    )
    db.add(chat)
    if result.usage is not None:
        db.add(usage_record(user_id, result.status, result.usage))
    db.commit()
    return chat


@router.get("/history", response_model=list[ChatRead])
def history(
    user: CurrentUser, db: Db,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    query = (
        select(Chat).where(Chat.user_id == user.id)
        .order_by(Chat.id.desc()).offset(offset).limit(limit)
    )
    return list(db.scalars(query))


@router.delete("/history/{chat_id}", status_code=204)
def delete_history(chat_id: Annotated[int, Path(gt=0)], user: CurrentUser, db: Db):
    result = db.execute(delete(Chat).where(Chat.id == chat_id, Chat.user_id == user.id))
    if result.rowcount == 0:
        raise HTTPException(404, "History item not found.")
    db.commit()
    return Response(status_code=204)

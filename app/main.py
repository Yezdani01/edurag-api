from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.config import Settings
from app.database import Base, connect
from app.dependencies import Db
from app.routes import auth, chat, users
from app.services.llm import GroqAnswerer
from app.services.rag import RagService
from app.services.retrieval import Retriever


def create_app(settings: Settings | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        config = settings or Settings.from_env()
        retriever = Retriever(config.corpus_path)
        engine, sessions = connect(config.database_url)
        answerer = None
        try:
            Base.metadata.create_all(engine)
            answerer = GroqAnswerer(config) if config.mode == "groq" else None
            app.state.settings = config
            app.state.sessions = sessions
            app.state.rag = RagService(retriever, answerer)
            yield
        finally:
            if answerer is not None:
                answerer.close()
            engine.dispose()

    api = FastAPI(title="EduRag API", version="1.0.0", lifespan=lifespan)

    @api.exception_handler(RequestValidationError)
    async def validation_error(_request: Request, error: RequestValidationError):
        errors = [{key: item[key] for key in ("loc", "msg", "type")} for item in error.errors()]
        return JSONResponse(status_code=422, content={"detail": errors})

    @api.get("/health", tags=["System"])
    def health(request: Request, db: Db):
        config = request.app.state.settings
        try:
            db.execute(text("SELECT 1"))
        except SQLAlchemyError:
            return JSONResponse(status_code=503, content={"status": "database_unavailable"})
        return {
            "status": "ok",
            "database": "ok",
            "mode": config.mode,
            "groq_configured": config.mode == "groq" and bool(config.groq_key),
        }

    for router in (auth.router, users.router, chat.router):
        api.include_router(router, prefix="/api/v1")
    return api


app = create_app()

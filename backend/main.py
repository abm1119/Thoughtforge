import os
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv  # type: ignore[import]
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import inspect as sqlalchemy_inspect  # type: ignore[import]
from sqlmodel import Session as SQLSession  # type: ignore[import]
from sqlmodel import SQLModel, create_engine, select, text  # type: ignore[import]

# Load .env from this file's project root (app/) with error handling
_env_path = Path(__file__).resolve().parent.parent / ".env"
if _env_path.exists():
    load_dotenv(_env_path)

try:
    # Supports running from `app/` with: uvicorn backend.main:app --reload
    from shared.models import (
        GeneratedContent,
        NotionConfig,
        User,
        VoiceProfile,
    )
    from shared.models import (
        Session as CaptureSession,
    )
except ImportError:
    # Supports running from repo root with: uvicorn app.backend.main:app --reload
    from app.shared.models import (
        GeneratedContent,
        NotionConfig,
        User,
        VoiceProfile,
    )
    from app.shared.models import (
        Session as CaptureSession,
    )
from .services.ai_service import AIService
from .services.notion_service import NotionService

# Configuration
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./thoughtforge.db")
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {},
)


def create_db_and_tables():
    SQLModel.metadata.create_all(engine)
    _ensure_schema_updates()


def _add_column_if_missing(table_name: str, column_name: str, ddl_type: str):
    inspector = sqlalchemy_inspect(engine)
    existing = {col["name"] for col in inspector.get_columns(table_name)}
    if column_name in existing:
        return
    with engine.begin() as conn:
        conn.execute(
            text(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {ddl_type}")
        )


def _ensure_schema_updates():
    # Lightweight compatibility migration for existing SQLite databases.
    _add_column_if_missing("voiceprofile", "tone_sample_text", "TEXT")
    _add_column_if_missing("session", "universal_capture", "TEXT")
    _add_column_if_missing("session", "raw_text", "TEXT")
    _add_column_if_missing("session", "raw_thoughts", "TEXT")


def get_session():
    with SQLSession(engine) as session:
        yield session


app = FastAPI(title="Writy Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # type: ignore
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    create_db_and_tables()


@app.get("/health")
def health_check():
    return {"status": "ok"}


# Authentication (Placeholder for now)
class UserCreate(BaseModel):
    email: str
    password: str


# Notion configuration models
class NotionConfigCreate(BaseModel):
    user_id: int
    notion_token: str
    database_id: str | None = None


class CreateDatabaseRequest(BaseModel):
    page_id: str


class GenerateContentRequest(BaseModel):
    content_types: list[str]
    apply_linkedin_framework: bool = False
    apply_saved_tone: bool = True
    selected_input_tags: list[str] | None = None
    provider: str = "groq"
    model: str = "openai/gpt-oss-120b"


@app.post("/users/", response_model=User)
def create_user(user: UserCreate, session: SQLSession = Depends(get_session)):  # noqa: B008
    db_user = User(email=user.email, hashed_password=user.password)
    session.add(db_user)
    session.commit()
    session.refresh(db_user)
    return db_user


# Voice Profile Management
@app.post("/voice_profile/", response_model=VoiceProfile)
def create_voice_profile(
    profile: VoiceProfile,
    session: SQLSession = Depends(get_session),  # noqa: B008
):
    # Check if exists, update if so
    statement = select(VoiceProfile).where(VoiceProfile.user_id == profile.user_id)
    existing = session.exec(statement).first()
    if existing:
        for key, value in profile.model_dump(exclude={"id"}).items():
            setattr(existing, key, value)
        session.add(existing)
        session.commit()
        session.refresh(existing)
        return existing

    session.add(profile)
    session.commit()
    session.refresh(profile)
    return profile


@app.get("/voice_profile/{user_id}", response_model=VoiceProfile | None)
def get_voice_profile(user_id: int, session: SQLSession = Depends(get_session)):  # noqa: B008
    statement = select(VoiceProfile).where(VoiceProfile.user_id == user_id)
    return session.exec(statement).first()


# Session Management (The Interview Flow)
@app.post("/sessions/", response_model=CaptureSession)
def create_or_get_session(user_id: int, session: SQLSession = Depends(get_session)):  # noqa: B008
    today = datetime.now().date()  # noqa: DTZ005
    statement = select(CaptureSession).where(
        CaptureSession.user_id == user_id, CaptureSession.date == today
    )
    db_session = session.exec(statement).first()

    if not db_session:
        db_session = CaptureSession(user_id=user_id, date=today)
        session.add(db_session)
        session.commit()
        session.refresh(db_session)
    return db_session


@app.patch("/sessions/{session_id}")
def update_session(
    session_id: int,
    data: dict,
    session: SQLSession = Depends(get_session),  # noqa: B008
):
    db_session = session.get(CaptureSession, session_id)
    if not db_session:
        raise HTTPException(status_code=404, detail="Session not found")

    for key, value in data.items():
        if hasattr(db_session, key):
            setattr(db_session, key, value)

    session.add(db_session)
    session.commit()
    session.refresh(db_session)
    return db_session


# Content Generation
@app.post("/generate/{session_id}")
def generate_content(
    session_id: int,
    request: GenerateContentRequest | list[str],
    session: SQLSession = Depends(get_session),  # noqa: B008
):
    db_session = session.get(CaptureSession, session_id)
    if not db_session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Get user profile
    statement = select(VoiceProfile).where(VoiceProfile.user_id == db_session.user_id)
    profile = session.exec(statement).first()
    if not profile:
        raise HTTPException(
            status_code=400,
            detail="User voice profile not found. Please complete onboarding first.",
        )

    if isinstance(request, list):
        content_types = request
        apply_linkedin_framework = False
        apply_saved_tone = True
        selected_input_tags = None
        provider = "groq"
        model = "openai/gpt-oss-120b"
    else:
        content_types = request.content_types
        apply_linkedin_framework = request.apply_linkedin_framework
        apply_saved_tone = request.apply_saved_tone
        selected_input_tags = request.selected_input_tags
        provider = request.provider
        model = request.model

    ai_service = AIService(provider=provider, model=model)
    session_data = {
        "universal_capture": db_session.universal_capture or db_session.raw_text or "",
        "selected_input_tags": selected_input_tags or [],
    }
    profile_data = profile.model_dump(exclude={"id", "user_id"})

    generated = ai_service.generate_content(
        session_data,
        profile_data,
        content_types,
        apply_linkedin_framework=apply_linkedin_framework,
        apply_saved_tone=apply_saved_tone,
    )

    # Check for errors from the AI service
    for g in generated:
        body = g["content_body"]
        if body.startswith(f"Error generating content via {provider}"):
            raise HTTPException(
                status_code=502,
                detail=f"{body}. Check API key and model availability.",
            )

    results = []
    for g in generated:
        content = GeneratedContent(
            session_id=session_id,
            content_type=g["content_type"],
            content_body=g["content_body"],
        )
        session.add(content)
        results.append(content)

    session.commit()
    for res in results:
        session.refresh(res)
    return results


# Notion Sync
@app.post("/sync/{content_id}")
def sync_to_notion(content_id: int, session: SQLSession = Depends(get_session)):  # noqa: B008
    content = session.get(GeneratedContent, content_id)
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")

    db_session = session.get(CaptureSession, content.session_id)
    statement = select(NotionConfig).where(NotionConfig.user_id == db_session.user_id)
    config = session.exec(statement).first()

    # allow fallback to environment variables if no config exists
    token = None
    database_id = None
    if config:
        token = config.notion_token
        database_id = config.database_id
    if not token:
        token = os.getenv("NOTION_TOKEN")
    if not database_id:
        database_id = os.getenv("NOTION_DATABASE_ID") or os.getenv("NOTION_PAGE_ID")

    if not token or not database_id:
        return {
            "status": "error",
            "message": "Notion not configured. Please connect Notion in settings.",
        }

    notion_service = NotionService(token=token)
    res = notion_service.sync_content(
        database_id=database_id,
        content=content.model_dump(),
        metadata={
            "date": str(db_session.date),
            "tags": ["ThoughtForge", content.content_type],
        },
    )

    if "id" in res:
        content.status = "synced"
        content.notion_page_id = res["id"]
        session.add(content)
        session.commit()
        session.refresh(content)
        return {"status": "success", "page_id": res["id"]}

    return res


# --- Notion configuration endpoints ---


@app.get("/notion-config/{user_id}", response_model=NotionConfig | None)
def get_notion_config(user_id: int, session: SQLSession = Depends(get_session)):  # noqa: B008
    statement = select(NotionConfig).where(NotionConfig.user_id == user_id)
    return session.exec(statement).first()


@app.post("/notion-config/", response_model=NotionConfig)
def create_or_update_notion_config(
    config: NotionConfigCreate,
    session: SQLSession = Depends(get_session),  # noqa: B008
):
    statement = select(NotionConfig).where(NotionConfig.user_id == config.user_id)
    existing = session.exec(statement).first()
    if existing:
        existing.notion_token = config.notion_token
        existing.database_id = config.database_id
        session.add(existing)
        session.commit()
        session.refresh(existing)
        return existing
    new = NotionConfig(**config.dict())
    session.add(new)
    session.commit()
    session.refresh(new)
    return new


@app.post("/notion-config/{user_id}/create_database")
def create_notion_database(
    user_id: int,
    request: CreateDatabaseRequest,
    session: SQLSession = Depends(get_session),  # noqa: B008
):
    # allow token from config or environment
    statement = select(NotionConfig).where(NotionConfig.user_id == user_id)
    config = session.exec(statement).first()
    token = (
        config.notion_token
        if config and config.notion_token
        else os.getenv("NOTION_TOKEN")
    )
    if not token:
        raise HTTPException(status_code=400, detail="No Notion token configured")
    notion_service = NotionService(token=token)
    res = notion_service.create_database(request.page_id)
    # if success and we have config, update the database_id
    if "id" in res:
        db_id = res["id"]
        if not config:
            config = NotionConfig(
                user_id=user_id, notion_token=token, database_id=db_id
            )
            session.add(config)
        else:
            config.database_id = db_id
            session.add(config)
        session.commit()
        session.refresh(config)
    return res


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)

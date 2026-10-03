from datetime import date as dt_date
from datetime import datetime

from sqlmodel import Field, Relationship, SQLModel


class VoiceProfile(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", unique=True)
    writing_style: str
    use_emojis: str
    primary_audience: str
    topics: str
    past_posts: str | None = None
    tone_sample_text: str | None = None
    sentence_structure: str

    user: "User" = Relationship(back_populates="voice_profile")


class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(unique=True, index=True)
    hashed_password: str
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    voice_profile: "VoiceProfile" = Relationship(back_populates="user")
    sessions: list["Session"] = Relationship(back_populates="user")


class Session(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    date: dt_date = Field(default_factory=dt_date.today)

    work_progress: str | None = None
    learning_growth: str | None = None
    build_in_public: str | None = None
    teaching_sharing: str | None = None
    thoughts_emotions: str | None = None
    universal_capture: str | None = None
    raw_text: str | None = None
    raw_thoughts: str | None = None

    is_completed: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    user: "User" = Relationship(back_populates="sessions")
    generated_contents: list["GeneratedContent"] = Relationship(
        back_populates="session"
    )


class GeneratedContent(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    session_id: int = Field(foreign_key="session.id")
    content_type: str
    title: str | None = None
    content_body: str
    status: str = Field(default="draft")
    notion_page_id: str | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

    session: "Session" = Relationship(back_populates="generated_contents")


class NotionConfig(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", unique=True)
    notion_token: str
    database_id: str | None = None
    is_active: bool = Field(default=True)

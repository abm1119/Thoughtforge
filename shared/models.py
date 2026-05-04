from datetime import date as dt_date, datetime
from typing import Optional, List
from sqlmodel import SQLModel, Field, Relationship

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(unique=True, index=True)
    hashed_password: str
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    voice_profile: Optional["VoiceProfile"] = Relationship(back_populates="user")
    sessions: List["Session"] = Relationship(back_populates="user")

class VoiceProfile(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", unique=True)
    writing_style: str
    use_emojis: str  # Never / Sparingly / Freely
    primary_audience: str
    topics: str
    past_posts: Optional[str] = None
    tone_sample_text: Optional[str] = None
    sentence_structure: str # short punchy / longer flowing
    
    user: User = Relationship(back_populates="voice_profile")

class Session(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    date: dt_date = Field(default_factory=dt_date.today)
    
    # Raw answers for each section
    work_progress: Optional[str] = None
    learning_growth: Optional[str] = None
    build_in_public: Optional[str] = None
    teaching_sharing: Optional[str] = None
    thoughts_emotions: Optional[str] = None
    universal_capture: Optional[str] = None
    raw_text: Optional[str] = None
    raw_thoughts: Optional[str] = None
    
    is_completed: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    user: User = Relationship(back_populates="sessions")
    generated_contents: List["GeneratedContent"] = Relationship(back_populates="session")

class GeneratedContent(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: int = Field(foreign_key="session.id")
    content_type: str # LinkedIn, Twitter, Blog, YouTube
    title: Optional[str] = None
    content_body: str
    status: str = Field(default="draft") # draft, synced
    notion_page_id: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    session: Session = Relationship(back_populates="generated_contents")

class NotionConfig(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", unique=True)
    notion_token: str
    database_id: Optional[str] = None
    is_active: bool = Field(default=True)

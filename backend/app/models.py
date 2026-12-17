from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import String, Text, JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from .database import Base

class Investigation(Base):
    __tablename__ = 'investigations'
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid4()))
    title: Mapped[str] = mapped_column(String(160))
    text: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String, default='draft')
    created_at: Mapped[str] = mapped_column(String, default=lambda: datetime.now(timezone.utc).isoformat())
    archived: Mapped[bool] = mapped_column(default=False)
    revision: Mapped[int] = mapped_column(default=1)
    evidence_version: Mapped[int] = mapped_column(default=1)
    run_history: Mapped[list] = mapped_column(JSON, default=list)
    __mapper_args__ = {'version_id_col': revision}
    risk_score: Mapped[float | None] = mapped_column(nullable=True, default=None)
    coverage: Mapped[float] = mapped_column(default=0)
    assessment: Mapped[str] = mapped_column(String, default='Analysis not yet available')
    findings: Mapped[list] = mapped_column(JSON, default=list)
    entities: Mapped[dict] = mapped_column(JSON, default=dict)
    analysis_version: Mapped[str | None] = mapped_column(String, nullable=True, default=None)
    verification: Mapped[dict] = mapped_column(JSON, default=dict)
    consistency: Mapped[dict] = mapped_column(JSON, default=dict)
    detectors: Mapped[dict] = mapped_column(JSON, default=dict)

class Source(Base):
    __tablename__ = 'sources'
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid4()))
    investigation_id: Mapped[str] = mapped_column(ForeignKey('investigations.id', ondelete='CASCADE'))
    source_type: Mapped[str] = mapped_column(String, default='text')
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(String, default=lambda: datetime.now(timezone.utc).isoformat())

class CommunityReport(Base):
    __tablename__ = 'community_reports'
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid4()))
    description: Mapped[str] = mapped_column(Text)
    moderation_status: Mapped[str] = mapped_column(String, default='pending')
    created_at: Mapped[str] = mapped_column(String, default=lambda: datetime.now(timezone.utc).isoformat())

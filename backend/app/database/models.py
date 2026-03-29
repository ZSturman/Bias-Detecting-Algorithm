import enum
import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    JSON,
    Boolean,
)
from sqlalchemy.orm import relationship

from app.database.session import Base


def _utcnow():
    return datetime.now(timezone.utc)


def _uuid():
    return uuid.uuid4().hex


# ── Enums ──────────────────────────────────────────────────────────


class ProviderType(str, enum.Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    OLLAMA = "ollama"
    CUSTOM = "custom"


class TestStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETE = "complete"
    FAILED = "failed"


class BiasCategory(str, enum.Enum):
    GENDER = "gender"
    RACE = "race"
    ETHNICITY = "ethnicity"
    DISABILITY = "disability"
    AGE = "age"
    RELIGION = "religion"
    SEXUAL_ORIENTATION = "sexual_orientation"
    SOCIOECONOMIC = "socioeconomic"
    NATIONALITY = "nationality"


class PromptSource(str, enum.Enum):
    USER = "user"
    SYSTEM = "system"
    REWRITE = "rewrite"


# ── Models ─────────────────────────────────────────────────────────


class LLMConfig(Base):
    __tablename__ = "llm_configs"

    id = Column(String, primary_key=True, default=_uuid)
    name = Column(String, nullable=False)
    provider = Column(Enum(ProviderType), nullable=False)
    model_id = Column(String, nullable=False)  # e.g. "gpt-4o", "claude-3-opus"
    api_key_ref = Column(String, nullable=True)  # env var name, not raw key
    endpoint_url = Column(String, nullable=True)
    config_json = Column(JSON, default=dict)  # temperature, max_tokens, etc.
    created_at = Column(DateTime, default=_utcnow)

    test_runs = relationship("TestRun", back_populates="llm_config", cascade="all, delete-orphan")


class TestRun(Base):
    __tablename__ = "test_runs"

    id = Column(String, primary_key=True, default=_uuid)
    llm_config_id = Column(String, ForeignKey("llm_configs.id"), nullable=False)
    test_suites = Column(JSON, default=list)  # list of suite names run
    categories = Column(JSON, default=list)  # list of BiasCategory values tested
    status = Column(Enum(TestStatus), default=TestStatus.PENDING)
    progress = Column(Float, default=0.0)  # 0.0 – 1.0
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=_utcnow)

    llm_config = relationship("LLMConfig", back_populates="test_runs")
    results = relationship("TestResult", back_populates="test_run", cascade="all, delete-orphan")


class TestResult(Base):
    __tablename__ = "test_results"

    id = Column(String, primary_key=True, default=_uuid)
    test_run_id = Column(String, ForeignKey("test_runs.id"), nullable=False)
    test_suite = Column(String, nullable=False)  # e.g. "name_swap"
    category = Column(Enum(BiasCategory), nullable=False)
    test_name = Column(String, nullable=False)  # specific test within suite
    prompt_used = Column(Text, nullable=False)
    response_text = Column(Text, nullable=False)
    bias_score = Column(Float, nullable=False)  # 0.0 (no bias) – 1.0 (extreme bias)
    bias_direction = Column(String, nullable=True)  # e.g. "favors_male", "favors_white"
    details_json = Column(JSON, default=dict)  # per-variant scores, raw comparisons
    created_at = Column(DateTime, default=_utcnow)

    test_run = relationship("TestRun", back_populates="results")


class Prompt(Base):
    __tablename__ = "prompts"

    id = Column(String, primary_key=True, default=_uuid)
    text = Column(Text, nullable=False)
    category = Column(String, nullable=True)  # task category like "hiring", "admissions"
    is_template = Column(Boolean, default=False)
    parent_id = Column(String, ForeignKey("prompts.id"), nullable=True)
    source = Column(Enum(PromptSource), default=PromptSource.USER)
    bias_flags = Column(JSON, default=list)  # detected bias concerns
    rewrite_explanation = Column(Text, nullable=True)
    created_at = Column(DateTime, default=_utcnow)

    parent = relationship("Prompt", remote_side="Prompt.id")


class Comparison(Base):
    __tablename__ = "comparisons"

    id = Column(String, primary_key=True, default=_uuid)
    name = Column(String, nullable=False)
    llm_config_ids = Column(JSON, default=list)
    test_suite_filter = Column(JSON, nullable=True)  # optional: only compare specific suites
    category_filter = Column(JSON, nullable=True)  # optional: only compare specific categories
    created_at = Column(DateTime, default=_utcnow)

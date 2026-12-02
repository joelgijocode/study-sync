from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    ARRAY,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    SmallInteger,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base

GOALS = ("pass", "solid", "mastery")
GROUP_PREFS = ("partner", "group", "either")
YEARS = ("freshman", "sophomore", "junior", "senior", "graduate")
ENVIRONMENTS = ("quiet_library", "group_study_room", "cafe", "online", "campus_lounge")


class Profile(Base):
    """One row per Supabase auth user; `id` equals auth.users.id."""

    __tablename__ = "profiles"
    __table_args__ = (
        CheckConstraint("preferred_group_size BETWEEN 2 AND 5", name="ck_profiles_group_size"),
        CheckConstraint(f"group_preference IN {GROUP_PREFS}", name="ck_profiles_group_pref"),
        CheckConstraint(f"year IS NULL OR year IN {YEARS}", name="ck_profiles_year"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    email: Mapped[str | None] = mapped_column(String(320))
    university_id: Mapped[str | None] = mapped_column(ForeignKey("universities.id"), index=True)
    display_name: Mapped[str] = mapped_column(String(80), default="")
    major: Mapped[str | None] = mapped_column(String(120))
    year: Mapped[str | None] = mapped_column(String(20))
    bio: Mapped[str | None] = mapped_column(String(500))
    group_preference: Mapped[str] = mapped_column(String(10), default="either")
    preferred_group_size: Mapped[int] = mapped_column(SmallInteger, default=4)
    environments: Mapped[list[str]] = mapped_column(ARRAY(String(32)), default=list)
    discoverable: Mapped[bool] = mapped_column(Boolean, default=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    onboarding_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    enrollments: Mapped[list[Enrollment]] = relationship(cascade="all, delete-orphan", lazy="selectin")
    availability: Mapped[list[AvailabilitySlot]] = relationship(
        cascade="all, delete-orphan", lazy="selectin",
        order_by="(AvailabilitySlot.weekday, AvailabilitySlot.start_min)",
    )
    topics: Mapped[list[ProfileTopic]] = relationship(cascade="all, delete-orphan", lazy="selectin")


class Enrollment(Base):
    __tablename__ = "enrollments"
    __table_args__ = (CheckConstraint(f"goal IN {GOALS}", name="ck_enrollments_goal"),)

    profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"),
                                                  primary_key=True)
    course_id: Mapped[str] = mapped_column(ForeignKey("courses.id"), primary_key=True, index=True)
    term: Mapped[str] = mapped_column(String(20))
    goal: Mapped[str] = mapped_column(String(10))


class ProfileTopic(Base):
    __tablename__ = "profile_topics"
    __table_args__ = (
        CheckConstraint("level BETWEEN 1 AND 5", name="ck_profile_topics_level"),
        CheckConstraint("source IN ('self', 'ai_confirmed')", name="ck_profile_topics_source"),
    )

    profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"),
                                                  primary_key=True)
    topic_id: Mapped[str] = mapped_column(ForeignKey("topics.id", ondelete="CASCADE"), primary_key=True)
    level: Mapped[int] = mapped_column(SmallInteger)
    source: Mapped[str] = mapped_column(String(16), default="self")


class AvailabilitySlot(Base):
    """Weekly recurring free time in the university's local timezone."""

    __tablename__ = "availability_slots"
    __table_args__ = (
        CheckConstraint("weekday BETWEEN 0 AND 6", name="ck_slots_weekday"),
        CheckConstraint("start_min >= 0 AND end_min <= 1440 AND end_min > start_min", name="ck_slots_range"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    weekday: Mapped[int] = mapped_column(SmallInteger)
    start_min: Mapped[int] = mapped_column(SmallInteger)
    end_min: Mapped[int] = mapped_column(SmallInteger)


class Block(Base):
    __tablename__ = "blocks"
    __table_args__ = (CheckConstraint("blocker_id <> blocked_id", name="ck_blocks_not_self"),)

    blocker_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"),
                                                  primary_key=True)
    blocked_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"),
                                                  primary_key=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


"""Versioned, tunable configuration for scoring and group formation."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Weights(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    schedule: float = Field(default=0.25, ge=0)
    complementarity: float = Field(default=0.20, ge=0)
    shared_courses: float = Field(default=0.15, ge=0)
    goals: float = Field(default=0.15, ge=0)
    reliability: float = Field(default=0.15, ge=0)
    preferences: float = Field(default=0.10, ge=0)

    @model_validator(mode="after")
    def _positive_total(self) -> Weights:
        if self.total() <= 0:
            raise ValueError("at least one weight must be positive")
        return self

    def total(self) -> float:
        return sum(self.model_dump().values())


class MatchingConfig(BaseModel):
    """Stored as JSON in the `matching_configs` table; every cached score records `version`."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    version: str = "v1"
    weights: Weights = Weights()
    schedule_target_minutes: int = Field(default=180, gt=0)
    min_block_minutes: int = Field(default=60, gt=0)
    complementarity_k: float = Field(default=3.0, gt=0)
    strong_min: int = Field(default=4, ge=1, le=5)
    weak_max: int = Field(default=2, ge=1, le=5)
    reliability_prior: float = Field(default=0.8, ge=0, le=1)
    reliability_alpha: float = Field(default=5.0, gt=0)

    @model_validator(mode="after")
    def _strong_above_weak(self) -> MatchingConfig:
        if self.weak_max >= self.strong_min:
            raise ValueError("weak_max must be below strong_min")
        return self


class GroupingConfig(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    lambda_mean: float = Field(default=0.40, ge=0)
    lambda_min: float = Field(default=0.20, ge=0)
    lambda_window: float = Field(default=0.25, ge=0)
    lambda_coverage: float = Field(default=0.15, ge=0)
    min_size: int = Field(default=3, ge=2)
    max_size: int = Field(default=5, ge=2)
    target_size: int = Field(default=4, ge=2)
    viable_threshold: float = Field(default=0.4, ge=0, le=1)
    size_penalty: float = Field(default=0.02, ge=0, description="per member, per seat away from preference")
    violation_penalty: float = Field(default=1.0, ge=0)
    time_limit_seconds: float = Field(default=2.0, gt=0)

    @model_validator(mode="after")
    def _sizes(self) -> GroupingConfig:
        if not self.min_size <= self.target_size <= self.max_size:
            raise ValueError("require min_size <= target_size <= max_size")
        return self


DEFAULT_CONFIG = MatchingConfig()
DEFAULT_GROUPING = GroupingConfig()

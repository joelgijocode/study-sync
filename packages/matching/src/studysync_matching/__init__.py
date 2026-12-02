"""StudySync matching engine: explainable pairwise compatibility and group formation.

Pure Python. No web framework, database or network dependencies.
"""

from .components import Component, ComponentResult, TopicRef, complementarity_score, smoothed_reliability
from .config import DEFAULT_CONFIG, DEFAULT_GROUPING, GroupingConfig, MatchingConfig, Weights
from .grouping import (
    FormedGroup,
    GroupEvaluator,
    GroupingResult,
    GroupQuality,
    baseline_groups,
    form_groups,
    suggest_members,
)
from .models import (
    Attendance,
    Catalog,
    Course,
    Goal,
    GroupPreference,
    Student,
    StudyEnvironment,
    TimeSlot,
    TopicRating,
)
from .scoring import FilterReason, MatchResult, hard_filter, rank_matches, score_pair

__all__ = [
    "DEFAULT_CONFIG", "DEFAULT_GROUPING", "Attendance", "Catalog", "Component", "ComponentResult",
    "Course", "FilterReason", "FormedGroup", "Goal", "GroupEvaluator", "GroupPreference",
    "GroupQuality", "GroupingConfig", "GroupingResult", "MatchResult", "MatchingConfig", "Student",
    "StudyEnvironment", "TimeSlot", "TopicRating", "TopicRef", "Weights", "baseline_groups",
    "complementarity_score", "form_groups", "hard_filter", "rank_matches", "score_pair",
    "smoothed_reliability", "suggest_members",
]
__version__ = "0.1.0"

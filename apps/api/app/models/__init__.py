"""SQLAlchemy models. Importing this package registers every table on Base.metadata."""

from .academic import Course, Topic, University
from .ai import LearningProfileDraft
from .matching import MatchingConfigRow
from .profile import AvailabilitySlot, Block, Enrollment, Profile, ProfileTopic
from .social import Connection, GroupMember, StudyGroup

__all__ = [
    "AvailabilitySlot", "Block", "Connection", "Course", "Enrollment", "GroupMember",
    "LearningProfileDraft", "MatchingConfigRow", "Profile", "ProfileTopic", "StudyGroup",
    "Topic", "University",
]

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(slots=True)
class CourseAttempt:
    student_id: str
    term_code: str
    course_code: str
    grade: str
    credits: float
    section_id: str | None = None
    attempt_number: int = 1


@dataclass(slots=True)
class EnrollmentRecord:
    student_id: str
    term_code: str
    status: str
    credits_attempted: float
    credits_earned: float


@dataclass(slots=True)
class BehavioralProfile:
    morning_aversion: float = 0.0
    workload_preference: float = 0.0
    peer_influence_susceptibility: float = 0.0
    schedule_compactness_preference: float = 0.0
    risk_tolerance: float = 0.0
    bottleneck_avoidance: float = 0.0


@dataclass(slots=True)
class StudentTwinState:
    student_id: str
    cohort_term: str
    current_term: str
    program_code: str
    academic_level: str
    status: str
    gpa: float
    credits_completed: float
    credits_attempted: float
    completed_courses: list[str] = field(default_factory=list)
    active_enrollments: list[str] = field(default_factory=list)
    in_progress_courses: list[str] = field(default_factory=list)
    transcript: list[CourseAttempt] = field(default_factory=list)
    enrollment_history: list[EnrollmentRecord] = field(default_factory=list)
    behavioral_profile: BehavioralProfile = field(default_factory=BehavioralProfile)
    declared_friends: list[str] = field(default_factory=list)
    holds: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Serialize the student twin state for downstream inspection."""
        return asdict(self)


def infer_academic_level(credits_completed: float) -> str:
    """Simple academic standing inference until institutional logic replaces it."""
    if credits_completed < 30:
        return "freshman"
    if credits_completed < 60:
        return "sophomore"
    if credits_completed < 90:
        return "junior"
    return "senior"


def is_passing_grade(grade: str) -> bool:
    return grade in {"A", "B", "C", "D"}


def is_in_progress_grade(grade: str) -> bool:
    return grade == "IP"

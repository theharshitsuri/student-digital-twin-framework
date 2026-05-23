from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class SectionContext:
    section_id: str
    course_code: str
    term_code: str
    meeting_pattern: str
    start_time: str
    credits: float = 3.0
    instructor: str | None = None
    capacity: int | None = None
    enrolled_peer_ids: list[str] = field(default_factory=list)
    inferred_peer_ids: list[str] = field(default_factory=list)
    friend_count: int = 0
    shared_pathway_score: float = 0.0


@dataclass(slots=True)
class GradePrediction:
    course_code: str
    grade_distribution: dict[str, float]
    expected_grade_points: float
    rationale: list[str] = field(default_factory=list)


@dataclass(slots=True)
class RetentionPrediction:
    persistence_probability: float
    dropout_risk: float
    risk_band: str
    rationale: list[str] = field(default_factory=list)


@dataclass(slots=True)
class CourseRecommendation:
    course_code: str
    section_id: str | None
    score: float
    rationale: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

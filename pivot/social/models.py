from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class StudentRelationship:
    source_student_id: str
    target_student_id: str
    declared_friend: bool = False
    shared_cohort: bool = False
    shared_course_count: int = 0
    shared_section_count: int = 0
    weight: float = 0.0
    rationale: list[str] = field(default_factory=list)


@dataclass(slots=True)
class SectionEntity:
    section_id: str
    course_code: str
    term_code: str
    meeting_pattern: str
    start_time: str
    credits: float = 3.0
    instructor: str | None = None
    capacity: int | None = None
    enrolled_student_ids: list[str] = field(default_factory=list)


@dataclass(slots=True)
class SocialSectionSignal:
    section_id: str
    friend_ids: list[str] = field(default_factory=list)
    inferred_peer_ids: list[str] = field(default_factory=list)
    shared_pathway_score: float = 0.0
    rationale: list[str] = field(default_factory=list)

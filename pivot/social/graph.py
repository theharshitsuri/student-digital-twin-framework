from __future__ import annotations

from itertools import combinations

from pivot.social.models import SectionEntity, SocialSectionSignal, StudentRelationship
from pivot.predictors.types import SectionContext
from pivot.twin.state import StudentTwinState


def _pair_key(left: str, right: str) -> tuple[str, str]:
    return tuple(sorted((left, right)))


def build_student_relationships(student_states: list[StudentTwinState]) -> dict[tuple[str, str], StudentRelationship]:
    relationships: dict[tuple[str, str], StudentRelationship] = {}
    students = {student.student_id: student for student in student_states}

    for student in student_states:
        for friend_id in student.declared_friends:
            if friend_id not in students:
                continue
            key = _pair_key(student.student_id, friend_id)
            relation = relationships.setdefault(
                key,
                StudentRelationship(
                    source_student_id=key[0],
                    target_student_id=key[1],
                ),
            )
            relation.declared_friend = True

    for left, right in combinations(student_states, 2):
        key = _pair_key(left.student_id, right.student_id)
        relation = relationships.setdefault(
            key,
            StudentRelationship(source_student_id=key[0], target_student_id=key[1]),
        )

        if left.cohort_term == right.cohort_term:
            relation.shared_cohort = True

        relation.shared_course_count = len(set(left.completed_courses) & set(right.completed_courses))

        left_sections = {
            attempt.section_id
            for attempt in left.transcript
            if attempt.section_id and attempt.grade != "IP"
        }
        right_sections = {
            attempt.section_id
            for attempt in right.transcript
            if attempt.section_id and attempt.grade != "IP"
        }
        relation.shared_section_count = len(left_sections & right_sections)

        weight = 0.0
        rationale: list[str] = []
        if relation.declared_friend:
            weight += 1.0
            rationale.append("declared friend edge")
        if relation.shared_cohort:
            weight += 0.2
            rationale.append("shared cohort")
        if relation.shared_course_count:
            weight += min(0.4, relation.shared_course_count * 0.05)
            rationale.append("shared completed coursework")
        if relation.shared_section_count:
            weight += min(0.5, relation.shared_section_count * 0.10)
            rationale.append("shared historical sections")

        relation.weight = round(weight, 4)
        relation.rationale = rationale

    return relationships


def build_section_entities(
    student_states: list[StudentTwinState],
    raw_sections: list[SectionContext] | None = None,
) -> dict[str, SectionEntity]:
    sections: dict[str, SectionEntity] = {}
    raw_section_map = {section.section_id: section for section in raw_sections or []}
    for student in student_states:
        for attempt in student.transcript:
            if not attempt.section_id:
                continue
            raw_section = raw_section_map.get(attempt.section_id)
            section = sections.setdefault(
                attempt.section_id,
                SectionEntity(
                    section_id=attempt.section_id,
                    course_code=attempt.course_code,
                    term_code=attempt.term_code,
                    meeting_pattern=raw_section.meeting_pattern if raw_section else "",
                    start_time=raw_section.start_time if raw_section else "",
                    credits=attempt.credits,
                    instructor=raw_section.instructor if raw_section else None,
                    capacity=raw_section.capacity if raw_section else None,
                ),
            )
            if student.student_id not in section.enrolled_student_ids:
                section.enrolled_student_ids.append(student.student_id)
    return sections


def enrich_section_signals(
    student_state: StudentTwinState,
    relationships: dict[tuple[str, str], StudentRelationship],
    section_entities: dict[str, SectionEntity],
) -> dict[str, SocialSectionSignal]:
    signals: dict[str, SocialSectionSignal] = {}
    friend_set = set(student_state.declared_friends)

    for section_id, section in section_entities.items():
        if section.term_code != student_state.current_term:
            continue

        friend_ids = sorted(friend_set & set(section.enrolled_student_ids))
        inferred_peer_ids: list[str] = []
        shared_pathway_score = 0.0
        rationale: list[str] = []

        for peer_id in section.enrolled_student_ids:
            if peer_id == student_state.student_id:
                continue
            key = _pair_key(student_state.student_id, peer_id)
            relation = relationships.get(key)
            if not relation:
                continue
            if relation.weight >= 0.25:
                inferred_peer_ids.append(peer_id)
                shared_pathway_score += relation.weight

        if friend_ids:
            rationale.append("declared friends present in section")
        if inferred_peer_ids:
            rationale.append("historical peer/pathway ties present in section")

        signals[section_id] = SocialSectionSignal(
            section_id=section_id,
            friend_ids=friend_ids,
            inferred_peer_ids=sorted(set(inferred_peer_ids)),
            shared_pathway_score=round(shared_pathway_score, 4),
            rationale=rationale,
        )

    return signals

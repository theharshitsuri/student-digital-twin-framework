from __future__ import annotations

from pivot.predictors.types import SectionContext
from pivot.social.graph import enrich_section_signals
from pivot.social.models import SectionEntity, StudentRelationship
from pivot.twin.state import StudentTwinState


def build_section_contexts_for_student(
    student_state: StudentTwinState,
    raw_sections: list[SectionContext],
    relationships: dict[tuple[str, str], StudentRelationship],
    section_entities: dict[str, SectionEntity],
) -> list[SectionContext]:
    signals = enrich_section_signals(student_state, relationships, section_entities)
    enriched: list[SectionContext] = []

    for section in raw_sections:
        signal = signals.get(section.section_id)
        if signal:
            enriched.append(
                SectionContext(
                    section_id=section.section_id,
                    course_code=section.course_code,
                    term_code=section.term_code,
                    meeting_pattern=section.meeting_pattern,
                    start_time=section.start_time,
                    credits=section.credits,
                    instructor=section.instructor,
                    capacity=section.capacity,
                    enrolled_peer_ids=signal.friend_ids,
                    inferred_peer_ids=signal.inferred_peer_ids,
                    friend_count=len(signal.friend_ids),
                    shared_pathway_score=signal.shared_pathway_score,
                )
            )
        else:
            enriched.append(section)
    return enriched

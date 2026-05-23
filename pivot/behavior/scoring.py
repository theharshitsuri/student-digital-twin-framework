from __future__ import annotations

from dataclasses import dataclass, field

from pivot.behavior.preferences import normalized_profile
from pivot.predictors.types import SectionContext
from pivot.twin.state import StudentTwinState


BOTTLENECK_COURSES = {
    "COP 3514",
    "CDA 3103",
    "COT 4400",
    "COP 4600",
}


@dataclass(slots=True)
class UtilityScore:
    total: float
    contributions: dict[str, float] = field(default_factory=dict)
    rationale: list[str] = field(default_factory=list)


def _meeting_day_count(meeting_pattern: str) -> int:
    return len({char for char in str(meeting_pattern).upper() if char.isalpha()})


def _is_early_section(start_time: str) -> bool:
    return str(start_time) < "09:00"


def score_section_fit(student_state: StudentTwinState, section: SectionContext) -> UtilityScore:
    profile = normalized_profile(student_state.behavioral_profile)
    contributions: dict[str, float] = {}
    rationale: list[str] = []

    morning_component = 0.0
    if _is_early_section(section.start_time):
        morning_component = -0.35 * profile.morning_aversion
        if morning_component:
            rationale.append("early start time penalized by morning-aversion preference")
    else:
        morning_component = 0.20 * profile.morning_aversion
        if morning_component:
            rationale.append("later start time rewarded by morning-aversion preference")
    contributions["morning_fit"] = round(morning_component, 4)

    day_count = _meeting_day_count(section.meeting_pattern)
    compactness_component = max(0, 4 - day_count) * 0.08 * profile.schedule_compactness_preference
    contributions["schedule_compactness"] = round(compactness_component, 4)
    if compactness_component:
        rationale.append("meeting pattern rewarded for schedule compactness")

    overlap = len(set(section.enrolled_peer_ids) & set(student_state.declared_friends))
    peer_component = overlap * 0.18 * profile.peer_influence_susceptibility
    contributions["peer_alignment"] = round(peer_component, 4)
    if peer_component:
        rationale.append("friend co-enrollment rewarded by peer-influence preference")

    inferred_overlap = len(set(section.inferred_peer_ids) - set(section.enrolled_peer_ids))
    pathway_component = inferred_overlap * 0.06 * profile.peer_influence_susceptibility
    pathway_component += section.shared_pathway_score * 0.10 * profile.peer_influence_susceptibility
    contributions["pathway_signal"] = round(pathway_component, 4)
    if pathway_component:
        rationale.append("shared-pathway and inferred peer signals improve section fit")

    hold_component = -0.05 if student_state.holds else 0.0
    contributions["administrative_friction"] = hold_component
    if hold_component:
        rationale.append("active administrative hold introduces caution penalty")

    total = round(sum(contributions.values()), 4)
    return UtilityScore(total=total, contributions=contributions, rationale=rationale)


def score_course_fit(student_state: StudentTwinState, course_code: str, section: SectionContext | None = None) -> UtilityScore:
    profile = normalized_profile(student_state.behavioral_profile)
    contributions: dict[str, float] = {}
    rationale: list[str] = []

    bottleneck_component = 0.0
    if course_code in BOTTLENECK_COURSES:
        bottleneck_component -= 0.25 * profile.bottleneck_avoidance
        bottleneck_component += 0.18 * profile.risk_tolerance
        rationale.append("bottleneck course adjusted by avoidance and risk preferences")
    contributions["bottleneck_tension"] = round(bottleneck_component, 4)

    workload_component = 0.0
    if section is not None:
        if section.credits >= 4:
            workload_component += 0.14 * profile.workload_preference
            rationale.append("higher-credit section rewarded by workload preference")
        else:
            workload_component += 0.08 * (1.0 - profile.workload_preference)
            rationale.append("lighter course load rewarded for lower workload preference")
    contributions["workload_fit"] = round(workload_component, 4)

    total = round(sum(contributions.values()), 4)
    return UtilityScore(total=total, contributions=contributions, rationale=rationale)

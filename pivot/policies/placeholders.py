from __future__ import annotations

from dataclasses import dataclass

from pivot.behavior.scoring import score_course_fit, score_section_fit
from pivot.policies.interfaces import CourseChoicePolicy
from pivot.predictors.types import CourseRecommendation, SectionContext
from pivot.twin.state import StudentTwinState


@dataclass(slots=True)
class HeuristicCourseChoicePolicy(CourseChoicePolicy):
    """Placeholder section-aware policy until sequence and behavioral models arrive."""

    def recommend(
        self,
        student_state: StudentTwinState,
        available_sections: list[SectionContext],
        max_recommendations: int = 5,
    ) -> list[CourseRecommendation]:
        recommendations: list[CourseRecommendation] = []
        excluded = set(student_state.completed_courses) | set(student_state.in_progress_courses)

        for section in available_sections:
            if section.course_code in excluded:
                continue

            score = 0.5
            rationale = ["baseline policy score"]
            section_score = score_section_fit(student_state, section)
            course_score = score_course_fit(student_state, section.course_code, section)
            score += section_score.total + course_score.total
            rationale.extend(section_score.rationale)
            rationale.extend(course_score.rationale)

            recommendations.append(
                CourseRecommendation(
                    course_code=section.course_code,
                    section_id=section.section_id,
                    score=round(score, 4),
                    rationale=rationale,
                    metadata={
                        "meeting_pattern": section.meeting_pattern,
                        "start_time": section.start_time,
                        "behavioral_breakdown": {
                            "section": section_score.contributions,
                            "course": course_score.contributions,
                        },
                    },
                )
            )

        recommendations.sort(key=lambda item: item.score, reverse=True)
        return recommendations[:max_recommendations]

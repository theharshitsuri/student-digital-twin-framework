from __future__ import annotations

from dataclasses import dataclass

from pivot.policies.interfaces import CourseChoicePolicy
from pivot.predictors.interfaces import GradePredictor, RetentionPredictor
from pivot.predictors.types import CourseRecommendation, GradePrediction, RetentionPrediction, SectionContext
from pivot.twin.state import StudentTwinState


@dataclass(slots=True)
class TwinDecisionEngine:
    grade_predictor: GradePredictor
    retention_predictor: RetentionPredictor
    course_choice_policy: CourseChoicePolicy

    def grade_outlook(
        self,
        student_state: StudentTwinState,
        course_code: str,
        section_context: SectionContext | None = None,
    ) -> GradePrediction:
        return self.grade_predictor.predict(student_state, course_code, section_context)

    def retention_outlook(self, student_state: StudentTwinState) -> RetentionPrediction:
        return self.retention_predictor.predict(student_state)

    def course_recommendations(
        self,
        student_state: StudentTwinState,
        available_sections: list[SectionContext],
        max_recommendations: int = 5,
    ) -> list[CourseRecommendation]:
        return self.course_choice_policy.recommend(
            student_state=student_state,
            available_sections=available_sections,
            max_recommendations=max_recommendations,
        )

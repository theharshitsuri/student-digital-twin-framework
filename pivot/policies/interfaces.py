from __future__ import annotations

from typing import Protocol

from pivot.predictors.types import CourseRecommendation, SectionContext
from pivot.twin.state import StudentTwinState


class CourseChoicePolicy(Protocol):
    def recommend(
        self,
        student_state: StudentTwinState,
        available_sections: list[SectionContext],
        max_recommendations: int = 5,
    ) -> list[CourseRecommendation]:
        """Return ranked course/section recommendations for one student."""

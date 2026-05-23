from __future__ import annotations

from typing import Protocol

from pivot.predictors.types import GradePrediction, RetentionPrediction, SectionContext
from pivot.twin.state import StudentTwinState


class GradePredictor(Protocol):
    def predict(
        self,
        student_state: StudentTwinState,
        course_code: str,
        section_context: SectionContext | None = None,
    ) -> GradePrediction:
        """Return a predicted grade distribution for one student-course pair."""


class RetentionPredictor(Protocol):
    def predict(self, student_state: StudentTwinState) -> RetentionPrediction:
        """Return persistence/dropout risk for one student state."""

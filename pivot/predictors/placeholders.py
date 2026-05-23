from __future__ import annotations

from dataclasses import dataclass

from pivot.predictors.types import GradePrediction, RetentionPrediction, SectionContext
from pivot.twin.state import StudentTwinState


GRADE_POINTS = {
    "A": 4.0,
    "B": 3.0,
    "C": 2.0,
    "D": 1.0,
    "F": 0.0,
}


def _normalize_distribution(distribution: dict[str, float]) -> dict[str, float]:
    total = sum(distribution.values())
    if total <= 0:
        return {grade: 0.0 for grade in distribution}
    return {grade: round(value / total, 6) for grade, value in distribution.items()}


@dataclass(slots=True)
class RuleBasedGradePredictor:
    """Placeholder grade predictor until real trained models are available."""

    def predict(
        self,
        student_state: StudentTwinState,
        course_code: str,
        section_context: SectionContext | None = None,
    ) -> GradePrediction:
        gpa = student_state.gpa
        distribution = {"A": 0.12, "B": 0.28, "C": 0.32, "D": 0.16, "F": 0.12}
        rationale = [f"baseline profile seeded from GPA={gpa:.3f}"]

        if gpa >= 3.5:
            distribution = {"A": 0.52, "B": 0.30, "C": 0.12, "D": 0.04, "F": 0.02}
            rationale.append("high GPA shifted distribution upward")
        elif gpa >= 3.0:
            distribution = {"A": 0.34, "B": 0.38, "C": 0.18, "D": 0.06, "F": 0.04}
            rationale.append("above-average GPA shifted distribution upward")
        elif gpa >= 2.5:
            distribution = {"A": 0.20, "B": 0.34, "C": 0.26, "D": 0.12, "F": 0.08}
            rationale.append("mid-range GPA kept a balanced profile")
        elif gpa < 2.0:
            distribution = {"A": 0.04, "B": 0.16, "C": 0.28, "D": 0.24, "F": 0.28}
            rationale.append("low GPA increased downside risk")

        if section_context and section_context.start_time < "09:00":
            penalty = student_state.behavioral_profile.morning_aversion * 0.08
            distribution["A"] = max(0.01, distribution["A"] - penalty)
            distribution["B"] = max(0.01, distribution["B"] - penalty * 0.5)
            distribution["C"] += penalty * 0.7
            distribution["D"] += penalty * 0.4
            distribution["F"] += penalty * 0.4
            rationale.append("early section penalized by morning-aversion preference")

        distribution = _normalize_distribution(distribution)
        expected = round(sum(GRADE_POINTS[grade] * weight for grade, weight in distribution.items()), 4)
        return GradePrediction(
            course_code=course_code,
            grade_distribution=distribution,
            expected_grade_points=expected,
            rationale=rationale,
        )


@dataclass(slots=True)
class RuleBasedRetentionPredictor:
    """Placeholder persistence model until trained retention models exist."""

    def predict(self, student_state: StudentTwinState) -> RetentionPrediction:
        dropout_risk = 0.12
        rationale = ["baseline persistence prior"]

        if student_state.gpa < 2.0:
            dropout_risk += 0.30
            rationale.append("low GPA materially increases risk")
        elif student_state.gpa < 2.5:
            dropout_risk += 0.12
            rationale.append("below-target GPA increases risk")
        elif student_state.gpa >= 3.2:
            dropout_risk -= 0.04
            rationale.append("strong GPA reduces risk")

        if student_state.holds:
            dropout_risk += 0.15
            rationale.append("active holds increase continuation risk")

        if student_state.credits_attempted - student_state.credits_completed > 9:
            dropout_risk += 0.10
            rationale.append("credit loss pattern suggests academic friction")

        if student_state.status in {"graduated"}:
            dropout_risk = 0.0
            rationale.append("graduated students are not at dropout risk")

        dropout_risk = max(0.0, min(0.95, round(dropout_risk, 4)))
        persistence_probability = round(1.0 - dropout_risk, 4)

        if dropout_risk >= 0.5:
            risk_band = "high"
        elif dropout_risk >= 0.25:
            risk_band = "moderate"
        else:
            risk_band = "low"

        return RetentionPrediction(
            persistence_probability=persistence_probability,
            dropout_risk=dropout_risk,
            risk_band=risk_band,
            rationale=rationale,
        )

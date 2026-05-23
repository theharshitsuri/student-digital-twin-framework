from __future__ import annotations

from dataclasses import dataclass, field

from pivot.policies.interfaces import CourseChoicePolicy
from pivot.predictors.interfaces import GradePredictor, RetentionPredictor
from pivot.predictors.types import CourseRecommendation, GradePrediction, RetentionPrediction, SectionContext
from pivot.twin.state import StudentTwinState


GRADE_POINTS = {"A": 4.0, "B": 3.0, "C": 2.0, "D": 1.0, "F": 0.0}


def _normalize(distribution: dict[str, float]) -> dict[str, float]:
    total = sum(distribution.values())
    return {grade: round(weight / total, 6) for grade, weight in distribution.items()}


@dataclass(slots=True)
class FixedDistributionGradePredictor(GradePredictor):
    distribution: dict[str, float] = field(
        default_factory=lambda: {"A": 0.25, "B": 0.35, "C": 0.20, "D": 0.10, "F": 0.10}
    )
    rationale_label: str = "configured manifest-backed grade predictor"

    def predict(
        self,
        student_state: StudentTwinState,
        course_code: str,
        section_context: SectionContext | None = None,
    ) -> GradePrediction:
        normalized = _normalize(self.distribution)
        expected = round(sum(GRADE_POINTS[grade] * weight for grade, weight in normalized.items()), 4)
        return GradePrediction(
            course_code=course_code,
            grade_distribution=normalized,
            expected_grade_points=expected,
            rationale=[self.rationale_label],
        )


@dataclass(slots=True)
class ThresholdRetentionPredictor(RetentionPredictor):
    low_gpa_risk: float = 0.55
    default_risk: float = 0.18
    cutoff_gpa: float = 2.5

    def predict(self, student_state: StudentTwinState) -> RetentionPrediction:
        dropout_risk = self.low_gpa_risk if student_state.gpa < self.cutoff_gpa else self.default_risk
        dropout_risk = max(0.0, min(0.95, round(dropout_risk, 4)))
        if dropout_risk >= 0.5:
            band = "high"
        elif dropout_risk >= 0.25:
            band = "moderate"
        else:
            band = "low"
        return RetentionPrediction(
            persistence_probability=round(1.0 - dropout_risk, 4),
            dropout_risk=dropout_risk,
            risk_band=band,
            rationale=["configured manifest-backed retention predictor"],
        )


@dataclass(slots=True)
class WeightedCourseChoicePolicy(CourseChoicePolicy):
    late_start_bonus: float = 0.25
    friend_bonus: float = 0.20
    early_penalty: float = 0.15

    def recommend(
        self,
        student_state: StudentTwinState,
        available_sections: list[SectionContext],
        max_recommendations: int = 5,
    ) -> list[CourseRecommendation]:
        excluded = set(student_state.completed_courses) | set(student_state.in_progress_courses)
        recommendations: list[CourseRecommendation] = []
        for section in available_sections:
            if section.course_code in excluded:
                continue
            score = 0.5
            rationale = ["configured manifest-backed course policy"]
            if section.start_time >= "10:00":
                score += self.late_start_bonus
                rationale.append("late start bonus")
            else:
                score -= self.early_penalty
                rationale.append("early start penalty")
            if section.friend_count or section.enrolled_peer_ids:
                score += self.friend_bonus
                rationale.append("friend presence bonus")
            recommendations.append(
                CourseRecommendation(
                    course_code=section.course_code,
                    section_id=section.section_id,
                    score=round(score, 4),
                    rationale=rationale,
                    metadata={"policy": "weighted_manifest_policy"},
                )
            )
        recommendations.sort(key=lambda item: item.score, reverse=True)
        return recommendations[:max_recommendations]

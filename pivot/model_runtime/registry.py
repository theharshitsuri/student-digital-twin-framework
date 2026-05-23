from __future__ import annotations

from typing import Any, Callable

from pivot.model_runtime.adapters import (
    FixedDistributionGradePredictor,
    ThresholdRetentionPredictor,
    WeightedCourseChoicePolicy,
)
from pivot.model_runtime.manifest import ComponentSpec, ModelManifest, load_manifest
from pivot.orchestration.decision_engine import TwinDecisionEngine
from pivot.policies.placeholders import HeuristicCourseChoicePolicy
from pivot.predictors.placeholders import RuleBasedGradePredictor, RuleBasedRetentionPredictor


Builder = Callable[[dict[str, Any]], Any]


GRADE_BUILDERS: dict[str, Builder] = {
    "placeholder_rule_based": lambda params: RuleBasedGradePredictor(),
    "fixed_distribution": lambda params: FixedDistributionGradePredictor(**params),
}

RETENTION_BUILDERS: dict[str, Builder] = {
    "placeholder_rule_based": lambda params: RuleBasedRetentionPredictor(),
    "threshold_retention": lambda params: ThresholdRetentionPredictor(**params),
}

COURSE_POLICY_BUILDERS: dict[str, Builder] = {
    "placeholder_heuristic": lambda params: HeuristicCourseChoicePolicy(),
    "weighted_policy": lambda params: WeightedCourseChoicePolicy(**params),
}


def _instantiate(spec: ComponentSpec, builders: dict[str, Builder], component_name: str):
    if spec.implementation not in builders:
        raise ValueError(f"Unknown {component_name} implementation: {spec.implementation}")
    return builders[spec.implementation](spec.parameters)


def build_engine_from_manifest(manifest: ModelManifest) -> TwinDecisionEngine:
    return TwinDecisionEngine(
        grade_predictor=_instantiate(manifest.grade_predictor, GRADE_BUILDERS, "grade_predictor"),
        retention_predictor=_instantiate(manifest.retention_predictor, RETENTION_BUILDERS, "retention_predictor"),
        course_choice_policy=_instantiate(manifest.course_choice_policy, COURSE_POLICY_BUILDERS, "course_choice_policy"),
    )


def build_engine_from_manifest_path(path: str) -> TwinDecisionEngine:
    manifest = load_manifest(path)
    return build_engine_from_manifest(manifest)

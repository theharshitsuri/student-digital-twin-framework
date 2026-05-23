from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
import json
from typing import Any


@dataclass(slots=True)
class ComponentSpec:
    implementation: str
    parameters: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class ModelManifest:
    grade_predictor: ComponentSpec
    retention_predictor: ComponentSpec
    course_choice_policy: ComponentSpec
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def validate_manifest(manifest: ModelManifest) -> list[str]:
    errors: list[str] = []
    for component_name, spec in (
        ("grade_predictor", manifest.grade_predictor),
        ("retention_predictor", manifest.retention_predictor),
        ("course_choice_policy", manifest.course_choice_policy),
    ):
        if not spec.implementation:
            errors.append(f"{component_name}: implementation is required")
        if not isinstance(spec.parameters, dict):
            errors.append(f"{component_name}: parameters must be a dictionary")

    distribution = manifest.grade_predictor.parameters.get("distribution")
    if distribution is not None:
        if not isinstance(distribution, dict) or not distribution:
            errors.append("grade_predictor: distribution must be a non-empty dictionary")
        else:
            invalid = [grade for grade, weight in distribution.items() if float(weight) < 0]
            if invalid:
                errors.append(f"grade_predictor: negative weights are not allowed for grades {invalid}")

    for param_name in ("low_gpa_risk", "default_risk", "cutoff_gpa"):
        if param_name in manifest.retention_predictor.parameters:
            value = manifest.retention_predictor.parameters[param_name]
            if not isinstance(value, (int, float)):
                errors.append(f"retention_predictor: {param_name} must be numeric")

    return errors


def load_manifest(path: str | Path) -> ModelManifest:
    payload = json.loads(Path(path).read_text())
    manifest = ModelManifest(
        grade_predictor=ComponentSpec(**payload["grade_predictor"]),
        retention_predictor=ComponentSpec(**payload["retention_predictor"]),
        course_choice_policy=ComponentSpec(**payload["course_choice_policy"]),
        metadata=payload.get("metadata", {}),
    )
    errors = validate_manifest(manifest)
    if errors:
        raise ValueError("; ".join(errors))
    return manifest

from __future__ import annotations

from dataclasses import dataclass

from pivot.twin.state import BehavioralProfile


@dataclass(frozen=True, slots=True)
class PreferenceDefinition:
    name: str
    description: str
    lower_bound: float = 0.0
    upper_bound: float = 1.0


PREFERENCE_DEFINITIONS = {
    "morning_aversion": PreferenceDefinition(
        name="morning_aversion",
        description="Preference to avoid early-morning sections, especially before 9 AM.",
    ),
    "workload_preference": PreferenceDefinition(
        name="workload_preference",
        description="Preference for heavier academic loads rather than lighter, low-stress schedules.",
    ),
    "peer_influence_susceptibility": PreferenceDefinition(
        name="peer_influence_susceptibility",
        description="How strongly peer presence affects course and section choice.",
    ),
    "schedule_compactness_preference": PreferenceDefinition(
        name="schedule_compactness_preference",
        description="Preference for fewer meeting days and more compact schedules.",
    ),
    "risk_tolerance": PreferenceDefinition(
        name="risk_tolerance",
        description="Willingness to take challenging or high-friction courses sooner.",
    ),
    "bottleneck_avoidance": PreferenceDefinition(
        name="bottleneck_avoidance",
        description="Preference to avoid difficult gateway or bottleneck courses when possible.",
    ),
}


def clamp_preference(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


def normalized_profile(profile: BehavioralProfile) -> BehavioralProfile:
    return BehavioralProfile(
        morning_aversion=clamp_preference(profile.morning_aversion),
        workload_preference=clamp_preference(profile.workload_preference),
        peer_influence_susceptibility=clamp_preference(profile.peer_influence_susceptibility),
        schedule_compactness_preference=clamp_preference(profile.schedule_compactness_preference),
        risk_tolerance=clamp_preference(profile.risk_tolerance),
        bottleneck_avoidance=clamp_preference(profile.bottleneck_avoidance),
    )

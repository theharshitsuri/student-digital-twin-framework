# Phase 3: Behavioral Layer

## Objective

Formalize student behavior as a first-class part of the architecture.

The earlier phases gave us:

- trustworthy student state
- modular predictor and policy interfaces

Phase 3 adds the next missing layer:

- explicit behavioral preference definitions
- reusable utility scoring for courses and sections
- behavior-aware recommendation flow

## Why this phase matters

This is the phase where the system starts to reflect human student choice rather than just institutional structure.

It supports the thesis idea that students do not only respond to prerequisites and degree rules. They also respond to:

- section start times
- peer presence
- schedule shape
- risk appetite
- desire to avoid difficult bottlenecks

## Behavioral Dimensions Added

- `morning_aversion`
- `workload_preference`
- `peer_influence_susceptibility`
- `schedule_compactness_preference`
- `risk_tolerance`
- `bottleneck_avoidance`

## Modules Added

### `behavior/preferences.py`

Defines the behavioral preference catalog and normalization helpers.

### `behavior/scoring.py`

Defines reusable utility scoring for:

- section fit
- course fit

These scores produce:

- a numeric utility value
- contribution breakdowns
- rationale strings

## Architectural Role

The behavior layer does not directly own policy decisions. Instead, it supplies structured behavior scores that the policy layer can consume.

That keeps the architecture clean:

- state stays in `twin/`
- behavior logic stays in `behavior/`
- recommendations stay in `policies/`

## What is Placeholder vs Final

The scoring rules in this phase are still transparent heuristics. They are not learned from real student data yet.

But the architecture now has the correct shape for later learned behavior models:

- learned section utility
- learned peer effects
- learned bottleneck avoidance patterns
- learned schedule preferences

## QA Expectations

Phase 3 must prove:

- preference normalization works
- section scoring responds to early vs later classes
- section scoring responds to peer overlap
- course scoring responds to bottleneck avoidance and risk tolerance
- the policy layer consumes the behavior scores and exposes them in recommendation metadata

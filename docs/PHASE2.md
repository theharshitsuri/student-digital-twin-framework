# Phase 2: Predictor and Policy Interfaces

## Objective

Define the model contract layer before any real ML training begins.

Phase 2 is where the pivot stops being only a data ingestion system and becomes a genuine twin architecture. The system now has explicit components responsible for:

- grade outlooks
- retention outlooks
- course/section recommendations

## Why this phase matters

If we wait until real data arrives to define these interfaces, model integration will be tangled and brittle. Instead, we define the contract now and let placeholder implementations satisfy it.

This gives us:

- stable module boundaries
- a clean path to later model replacement
- architecture that can be QA-tested before training data exists

## Components Added

### Predictors

- `GradePredictor`
- `RetentionPredictor`

These consume `StudentTwinState` and return typed prediction objects.

### Policy

- `CourseChoicePolicy`

This consumes `StudentTwinState` plus available section context and returns ranked recommendations.

### Placeholder Implementations

The current implementations are not final models. They are placeholders that:

- obey the interface contract
- use transparent heuristics
- remain isolated from the twin state model itself

This means they can later be swapped out for:

- trained grade models
- trained retention models
- learned sequence-based course choice models

## Orchestration

The `TwinDecisionEngine` provides one coordination point that future simulation or update flows can call. This prevents future app logic from wiring predictors together ad hoc.

## QA Expectations

Phase 2 must prove:

- interfaces return the expected output shapes
- grade probabilities are valid distributions
- retention predictions remain in valid numeric bounds
- course recommendations are ranked and respect exclusion rules
- behavior-aware placeholder logic actually responds to inputs such as morning aversion and friend co-enrollment

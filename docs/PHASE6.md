# Phase 6: Model Replacement Scaffolding

## Objective

Make it possible to swap placeholder components for configured model-backed components without rewriting the orchestration layer.

## What was added

### Manifest format

The system now supports a manifest describing which implementation should back each major component:

- grade predictor
- retention predictor
- course choice policy

### Registry / factory layer

A runtime registry now instantiates implementations from that manifest.

This means the architecture can move from:

- placeholder rule-based modules

to:

- configured model-backed modules

without changing the rest of the twin pipeline.

### Adapters

The current Phase 6 adapters are still lightweight stand-ins, but they prove the replacement mechanism works.

## Why this phase matters

Before this phase, the project had clean interfaces but no standardized swap mechanism.

After this phase:

- the twin can be configured through manifests
- components can be replaced independently
- future trained artifacts have a clear insertion point

This is the final step that makes the project architecture complete even before real training data is available.

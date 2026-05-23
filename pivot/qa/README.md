# QA for Pivot

This folder contains dedicated quality-assurance assets for the pivot workspace.

The rule going forward is:

- every major phase gets a QA folder
- every major phase has positive and negative checks
- a phase is not considered complete until its QA runner passes

## Layout

```text
pivot/qa/
├── README.md
├── fixtures/
│   └── phase1_5/
│       ├── valid_snapshot/
│       ├── invalid_term/
│       ├── unknown_student/
│       ├── missing_section/
│       ├── duplicate_transcript/
│       └── impossible_credits/
├── phase1_5/
│   └── run_checks.py
└── results/
```

## Phase 1 + 1.5 QA Scope

The current QA runner checks:

- the valid snapshot fixture loads successfully
- term utility functions behave correctly
- malformed term codes are rejected
- unknown student references are rejected
- missing section references are rejected
- duplicate transcript rows are rejected
- impossible enrollment credits are rejected

Phase 2 QA checks:

- predictor interfaces return valid output shapes
- grade distributions sum to 1
- morning-aversion logic changes placeholder grade outlooks
- retention outputs stay inside numeric bounds and respond to risk signals
- course recommendation policy excludes already-completed work and ranks behavior-aware options sensibly

Phase 3 QA checks:

- preference normalization clamps out-of-range values
- section utility responds to morning and peer signals
- course utility responds to bottleneck avoidance and risk tolerance
- policy recommendation metadata exposes behavioral scoring breakdowns

Phase 4 QA checks:

- student relationships are inferred and weighted
- section entities capture enrolled-student membership
- social signals expose friends and inferred peers
- section contexts are enriched with peer-aware metadata

Phase 5 QA checks:

- alias mapping converts institutional-style headers into canonical ones
- activation preflight passes on a valid mapped dataset
- activation preflight fails safely when required files are missing

Phase 6 QA checks:

- manifests load correctly
- runtime registry instantiates configured components
- configured predictors change outputs without code rewiring
- configured course policy ranks options using manifest-backed behavior

Integration QA checks:

- snapshot transcript ordering follows academic term semantics
- social enrichment and runtime-configured decision components work together end-to-end

## Running QA

From the repo root:

```bash
.venv/bin/python -m pivot.qa.phase1_5.run_checks
```

The runner prints a summary and writes a JSON artifact to `pivot/qa/results/phase1_5_results.json`.

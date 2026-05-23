# Student Digital Twin Framework

A modular, QA-backed framework for building a behaviorally informed student digital twin for higher education.

This repository contains the architectural foundation for a student digital twin system, including:

- student-state reconstruction from institutional-style data
- validation and term-aware snapshot loading
- modular prediction and course-choice interfaces
- behavioral preference modeling
- social and section-aware context modeling
- real-data activation tooling
- manifest-driven model replacement scaffolding
- phase-by-phase QA coverage

## Repository Purpose

This project is designed to answer a practical research need:

how do we build a student digital twin architecture that is ready for real institutional data, even before full access to that data is available?

The framework is complete at the architectural level. It is not yet a live production twin, because the final activation step still depends on real anonymized university data and trained models.

## Current Status

Completed:

- Phase 1: student twin state + data ingestion
- Phase 1.5: hardening + validation
- Phase 2: predictor and policy interfaces
- Phase 3: behavioral layer
- Phase 4: social and section-aware layer
- Phase 5: real-data activation readiness
- Phase 6: model replacement/runtime scaffolding

All implemented phases have QA runners and saved QA result artifacts.

## What This Repository Contains

### Core framework

- `twin/`  
  Canonical student-state definitions.

- `data_ingestion/`  
  Schema validation, term utilities, ETL, and snapshot loading.

- `predictors/`  
  Grade and retention prediction interfaces plus placeholder implementations.

- `policies/`  
  Course/section choice policy interfaces and placeholder behavior-aware implementations.

- `behavior/`  
  Preference definitions and utility scoring for student choices.

- `social/`  
  Student relationship modeling, peer signals, and section-aware context enrichment.

- `orchestration/`  
  Decision-engine coordination layer.

- `activation/`  
  Real-data mapping and preflight tooling.

- `model_runtime/`  
  Manifest-driven component replacement scaffolding.

### Documentation and QA

- `docs/`  
  Phase-by-phase technical documentation.

- `qa/`  
  Phase QA runners, fixtures, and result artifacts.

- `tests/fixtures/`  
  Canonical mock institutional-style datasets used by the framework.

## How Real Data Plugs In Later

When anonymized institutional data becomes available, the expected workflow is:

1. Map institutional column names into the framework's canonical schema.
2. Run activation preflight checks.
3. Inspect the preflight report for missing fields or semantic issues.
4. Load a real semester snapshot into `StudentTwinState` objects.
5. Replace placeholder predictors and policies with trained model-backed implementations through the manifest/runtime layer.

## Limitations

This repository currently includes placeholder logic in places where real trained models would eventually be used.

Examples:

- grade prediction
- retention prediction
- course choice policy
- peer/social weights

These components are intentionally modular so they can be replaced cleanly later.

## Running QA

From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python -m qa.phase1_5.run_checks
python -m qa.phase2.run_checks
python -m qa.phase3.run_checks
python -m qa.phase4.run_checks
python -m qa.phase5.run_checks
python -m qa.phase6.run_checks
python -m qa.integration.run_checks
```

## Recommended Reading Order

1. `PROJECT_STATUS.md`
2. `ARCHITECTURE.md`
3. `NEXT_STEPS.md`
4. `docs/PHASE1.md` through `docs/PHASE6.md`

## Research Positioning

The best description of this repository is:

**a digital-twin-ready student modeling framework**

It is more advanced than a simple simulation scaffold because it includes formal state, behavior, social context, activation tooling, and configurable runtime components.

It is not yet a live institutional digital twin because that final stage requires real data access and trained models.

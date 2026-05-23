# Phase 1: Data Ingestion and State Initialization

## Objective

Build the twin-ready foundation without requiring access to real USF data yet.

The output of Phase 1 is not an ML model. It is a clean, trustworthy pipeline that can:

1. read institutional-style raw data
2. validate that the data is structurally sound
3. transform it into a canonical student twin state
4. initialize the system as of any requested academic term

## Why this matters

The current simulation starts from synthetic profiles designed for an ABM. A real digital twin eventually needs to start from the university's observed state. That means the most important first step is to define:

- what the student state is
- what raw records are required to reconstruct that state
- how those records get normalized and loaded

## Phase 1 Scope

Included:

- data contracts for student roster, transcript history, term enrollment, and section schedule data
- transformation of raw records into `StudentTwinState`
- snapshot loading for a requested term
- mock data fixtures that imitate future institutional files

Not included:

- predictive model training
- peer network inference
- real-time synchronization
- intervention optimization

## Design Principle

Raw institutional data is often messy and fragmented. The twin should therefore be built from **events and snapshots**, not from one giant synthetic student blob.

Phase 1 treats the following as first-class sources:

- student roster rows
- transcript events
- enrollment events
- section offerings

These are assembled into a twin-ready state object only after validation.

## Snapshot Semantics

Phase 1.5 makes the snapshot rules explicit:

- `completed_courses` means courses with final passing grades `A`, `B`, `C`, or `D`
- `in_progress_courses` means courses in the snapshot term with grade `IP`
- `active_enrollments` is currently equivalent to `in_progress_courses`
- transcript history includes all attempts up to and including the snapshot term
- enrollment history includes all term-level enrollment rows up to and including the snapshot term

This matters because predictive models later need stable meanings for "completed", "active", and "historical".

## Placeholder Fields

Some fields in the current fixture data are placeholders for future institutional enrichment:

- behavioral preferences such as morning aversion
- bottleneck avoidance
- declared friend links
- risk tolerance

These are intentionally included now so the twin state has the right shape, even before real institutional data is available to estimate them empirically.

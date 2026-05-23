# Architecture Overview

## High-Level Flow

The framework is organized as a layered system:

1. `data_ingestion/`
   Reads and validates institutional-style raw data.

2. `twin/`
   Defines the canonical `StudentTwinState`.

3. `predictors/` and `policies/`
   Defines modular interfaces for predictions and choices.

4. `behavior/`
   Converts student preferences into utility signals.

5. `social/`
   Adds peer and section-aware contextual enrichment.

6. `orchestration/`
   Connects predictors and policies through a decision engine.

7. `activation/`
   Supports real-data onboarding.

8. `model_runtime/`
   Supports manifest-driven replacement of placeholder components.

## Design Principles

- Separate state from behavior.
- Separate prediction contracts from implementations.
- Keep placeholder logic isolated so real models can replace it later.
- Treat validation and QA as first-class architecture.
- Support real-data activation without redesign.

## Why This Matters

This architecture allows the project to evolve in stages:

- first as a twin-ready framework
- later as a real-data-powered digital twin

without having to rebuild the system from scratch.

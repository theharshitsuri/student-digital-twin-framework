# Phase 4: Social and Section-Aware Twin Layer

## Objective

Represent how students are influenced by people and sections, not just by courses and degree rules.

Phase 3 introduced behavioral preferences. Phase 4 adds explicit social structure:

- relationship edges between students
- section entities with enrolled peers
- social signals that enrich section choice

## What was added

### Student relationships

The system now builds relationship objects using:

- declared friend links
- shared cohort membership
- shared completed coursework
- shared historical section overlap

These relationships receive a weight and rationale so the architecture can later evolve from heuristics to learned peer effects.

### Section entities

Sections are now treated as their own objects with:

- section id
- course id
- term
- enrollment membership
- timing metadata

### Social signals for section choice

For each student and section, the system can now derive:

- declared friends present in the section
- inferred peers with strong pathway overlap
- shared-pathway score

These signals flow back into section choice through enriched `SectionContext` objects.

## Architectural value

This phase matters because it introduces a proper social layer without collapsing everything into the policy logic.

The separation is now:

- `social/` owns relationships and section-aware context
- `behavior/` owns preference scoring
- `policies/` consumes both

## What is still placeholder

Relationship weights are still heuristic. They are not yet learned from real institutional data.

But the architecture is now ready for:

- learned peer influence models
- section-level social reinforcement
- richer co-enrollment prediction

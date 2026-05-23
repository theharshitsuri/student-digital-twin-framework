# Pivot Roadmap: Next Phases

This roadmap starts from the completed Phase 1 ingestion backbone and lays out the next build sequence for the pivot workspace.

The guiding principle is:

- do not jump straight into model training
- make the architecture modular first
- treat behavior and social context as first-class twin components
- keep the system ready for real data activation the moment access is available

---

## Current Status

Completed in Phase 1:

- canonical `StudentTwinState`
- raw data contracts for students, transcripts, enrollments, and sections
- ETL pipeline that converts raw institutional-style files into twin-ready state objects
- term snapshot loading
- mock fixture data for development without real USF access

This means the system can now reconstruct student state from records instead of inventing students first.

---

## Phase 1.5: Hardening the Backbone

### Goal

Make Phase 1 robust enough that later predictor and behavior modules can safely depend on it.

### What we will build

1. Stronger validation rules
   - invalid grades
   - duplicate attempts
   - impossible credits
   - orphan transcript rows for unknown students
   - malformed term codes

2. Better term and calendar utilities
   - term comparison helpers
   - next-term calculation
   - academic year helpers
   - support for Spring, Summer, Fall transitions

3. More explicit snapshot semantics
   - what counts as completed
   - what counts as active enrollment
   - how in-progress courses are represented
   - how status fields are interpreted

4. Clear placeholder documentation
   - which fields are synthetic stand-ins today
   - which fields are expected from future institutional data
   - which values are learned later rather than ingested

### Deliverables

- validation expansion in the ingestion layer
- term utility module
- improved fixture coverage
- updated docs

### Why this phase matters

Every model later will depend on the trustworthiness of student state. This phase reduces silent data errors before they spread.

---

## Phase 2: Predictor and Policy Interfaces

### Goal

Define the model interface layer before training any real model.

This is where the pivot stops being just a data pipeline and starts becoming a true twin architecture.

### What we will build

1. Grade prediction interface
   - `GradePredictor`
   - input: `StudentTwinState`, course, section context
   - output: grade distribution or pass/fail risk

2. Retention prediction interface
   - `RetentionPredictor`
   - input: `StudentTwinState`
   - output: persistence risk / stopout risk / dropout hazard

3. Course choice interface
   - `CourseChoicePolicy`
   - input: `StudentTwinState`, available sections, institutional constraints
   - output: ranked course or section choices

4. Placeholder implementations
   - rule-based fallback implementations that satisfy the interface
   - these should be simple and isolated, not embedded directly in the student model

5. Twin orchestration contract
   - define how a future simulation/update engine calls these modules
   - define how outputs are stored back into student state

### Deliverables

- predictor interface module(s)
- baseline placeholder implementations
- architecture docs explaining module boundaries

### Why this phase matters

Once this is in place, real trained models can later replace the placeholders without forcing a redesign.

---

## Phase 3: Behavioral Layer

### Goal

Turn student behavior into a formal part of the architecture instead of leaving it as an informal idea.

### Core behavioral dimensions

1. Morning-class aversion
   - students may prefer to avoid early classes
   - should influence section choice and possibly academic performance

2. Workload preference
   - some students tolerate heavy credit loads
   - others prefer lighter terms or avoid difficult course bundles

3. Peer influence susceptibility
   - some students are more likely to copy friend pathways or co-enroll

4. Schedule compactness preference
   - students may prefer fewer campus days or clustered schedules

5. Risk tolerance
   - students differ in willingness to take hard gateway courses early

6. Bottleneck avoidance
   - students may delay difficult or high-failure courses

### What we will build

1. Behavioral profile refinement
   - formalize scales and definitions for each preference

2. Section utility scoring
   - score sections using time, meeting pattern, friend presence, and fit with preferences

3. Course utility scoring
   - score candidate courses using degree urgency, prerequisites, difficulty, peer effects, and preferences

4. Behavior hooks into course choice
   - connect these scores into the `CourseChoicePolicy`

### Deliverables

- behavior model module
- preference definitions
- utility-scoring framework
- examples using the existing mock fixture data

### Why this phase matters

This is the phase that makes the system feel like a student twin rather than a transcript-only forecasting engine.

---

## Phase 4: Social and Section-Aware Twin Layer

### Goal

Represent how students are influenced by people and sections, not just courses and credits.

### What we will build

1. Student relationship representation
   - declared friends
   - inferred peer links from shared sections or cohort overlap

2. Section entities
   - start time
   - meeting pattern
   - instructor
   - capacity
   - enrolled peers

3. Peer-aware signals
   - friend already enrolled
   - shared historical pathways
   - social reinforcement for difficult courses

4. Section-level choice mechanics
   - choose between multiple sections of the same course
   - capture avoidance of 8 AM sections
   - capture friend co-enrollment effects

### Deliverables

- social graph representation
- section model
- peer-aware section choice logic

### Why this phase matters

This is where the architecture starts matching your vision of real student behavior:

- “students take classes with friends”
- “students avoid 8 AM classes”
- “students make human, imperfect choices”

---

## Phase 5: Real-Data Activation Readiness

### Goal

Make it operationally easy to switch from mock data to real institutional data later.

### What we will build

1. Activation checklist
   - minimum required files
   - required identifiers
   - mandatory columns
   - acceptable missingness

2. Mapping guides
   - how institutional column names map into our data contract
   - how transcript events map into attempts
   - how term codes are normalized

3. Privacy-safe assumptions
   - anonymized IDs only
   - no direct PII in twin state
   - controlled metadata fields

4. “Day one with real data” workflow
   - validate raw files
   - map them to canonical schema
   - load snapshot
   - inspect twin states
   - identify data gaps before model training

### Deliverables

- activation doc
- mapping templates
- validation checklist

### Why this phase matters

When real data finally arrives, we want activation to be a short engineering step, not a second design project.

---

## Phase 6: Model Replacement Once Data Arrives

### Goal

Swap placeholder policies for trained predictive models.

### Priority order

1. Grade prediction
   - likely baseline: tree-based tabular model

2. Retention/dropout prediction
   - likely baseline: logistic or hazard-style model

3. Course choice prediction
   - likely baseline: constrained sequential model or Markov-style pathway model

4. Section choice and peer effects
   - preference-aware and network-aware selection

### Deliverables

- trained models
- evaluation reports
- replacement of placeholder implementations

---

## Recommended Build Order

The practical order from today is:

1. Phase 1.5
2. Phase 2
3. Phase 3
4. Phase 4
5. Phase 5
6. Phase 6 when data becomes available

---

## Summary

The next steps are not “go get data and train models immediately.”

The next steps are:

- harden the ingestion backbone
- define predictor interfaces
- formalize behavioral modeling
- formalize social and section-aware choice
- prepare the activation path for real institutional data

That sequence keeps the architecture clean and ensures the system is genuinely twin-ready rather than just another simulation waiting for data.

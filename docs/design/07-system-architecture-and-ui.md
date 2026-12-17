# 7. System Architecture and User Interface

## 7.1 Architecture Principle

The system shall use a modular layered architecture.

The scheduling engine must remain independent of Streamlit.

The UI is responsible for presentation and user interaction, not algorithm implementation.

## 7.2 Architecture Overview

```text
                 STREAMLIT UI
                      |
                      v
             APPLICATION SERVICES
                      |
          +-----------+-----------+
          |           |           |
          v           v           v
        DOMAIN    ALGORITHMS   EVALUATION
        MODELS
          |           |           |
          v           v           v
        DATA      SCHEDULING   REPORTING
        LOADER
          |
          v
       EXPORTERS
```

## 7.3 Presentation Layer

Responsibilities:

- Dataset upload.
- Sample dataset selection.
- Dataset statistics.
- Algorithm configuration.
- Scheduling execution controls.
- Timetable visualization.
- Graph visualization.
- Evaluation charts.
- Result export.

Technology: Streamlit.

## 7.4 Application Layer

Responsibilities:

- Coordinate scheduling operations.
- Invoke selected algorithms.
- Coordinate validation.
- Start optimization.
- Collect evaluation results.
- Return structured results to the UI.

The application layer shall expose clear service interfaces.

## 7.5 Domain Layer

Contains core entities and domain rules:

- Student.
- Examination.
- Room.
- Timeslot.
- Timetable.
- Scheduling constraints.
- Assignment representation.

It must not depend on Streamlit.

## 7.6 Algorithm Layer

Contains:

- First-Fit.
- DSatur.
- Simulated Annealing.
- Candidate generation.
- Backtracking.
- Neighborhood operations.

The algorithms shall not depend on presentation components.

## 7.7 Evaluation Layer

Contains:

- Objective-function calculation.
- Hard-constraint evaluation.
- Performance metrics.
- Algorithm comparison.
- Experiment summaries.

## 7.8 Infrastructure Layer

Contains:

- JSON loading.
- JSON export.
- CSV export.
- Configuration support.
- File handling.

## 7.9 Initial Project Structure

```text
exam-timetable-optimizer/
│
├── app.py
│
├── pages/
│   ├── 1_Dataset.py
│   ├── 2_Configuration.py
│   ├── 3_Results.py
│   └── 4_Evaluation.py
│
├── src/
│   └── scheduler/
│       ├── domain/
│       │   ├── models.py
│       │   ├── timetable.py
│       │   └── constraints.py
│       │
│       ├── data/
│       │   ├── loader.py
│       │   └── validator.py
│       │
│       ├── graph/
│       │   └── conflict_graph.py
│       │
│       ├── algorithms/
│       │   ├── first_fit.py
│       │   ├── dsatur.py
│       │   └── simulated_annealing.py
│       │
│       ├── scheduling/
│       │   ├── room_allocator.py
│       │   └── candidate_generator.py
│       │
│       ├── optimization/
│       │   ├── objective.py
│       │   ├── neighborhood.py
│       │   └── acceptance.py
│       │
│       ├── evaluation/
│       │   ├── evaluator.py
│       │   ├── metrics.py
│       │   └── comparison.py
│       │
│       ├── services/
│       │   └── scheduling_service.py
│       │
│       └── infrastructure/
│           ├── exporters.py
│           └── configuration.py
│
├── tests/
│   ├── unit/
│   └── integration/
│
├── data/
│   ├── examples/
│   ├── benchmarks/
│   └── uploads/
│
├── results/
├── docs/
├── pyproject.toml
├── uv.lock
├── .gitignore
└── README.md
```

This is the target organization, not a requirement to create every empty file before implementation.

The Streamlit interface uses the multipage `pages/` convention. Each file in `pages/` implements one screen, while `app.py` remains the thin entry point that configures the app and wires screens to application services. Presentation modules must not contain algorithm logic.

Uploaded datasets are written to `data/uploads/`. This directory holds runtime artifacts only, is excluded from version control, and is not a system of record.

## 7.10 UI Requirements

### Dataset Section

Users shall be able to:

- Upload JSON datasets.
- Load sample datasets.
- View dataset statistics.
- Inspect validation errors.
- Inspect input entities.

Uploaded files are stored in `data/uploads/` (gitignored). They are retained only as runtime artifacts and are not committed to version control.

### Algorithm Configuration Section

Users shall be able to:

- Select First-Fit or DSatur.
- Configure the DSatur search-node limit.
- Enable or disable Simulated Annealing after successful DSatur scheduling.
- Configure SA parameters.
- Specify random seeds.

### Results Section

The application should display:

- Scheduling status.
- Examination timetable.
- Room assignments.
- Validation results.
- Initial and final objective cost.
- Execution time.
- Room utilization.
- Optimization history.

### Visualization Section

The application should provide:

- Conflict graph visualization.
- Timetable visualization.
- Objective-cost charts.
- Algorithm comparison charts.
- Room utilization charts.

The application must distinguish the current SA cost from the best-so-far cost.

### Export Section

Users shall be able to export timetable and evaluation data in JSON and CSV formats.

## 7.11 Future Interface Migration

A future version may replace Streamlit with:

- React and TypeScript frontend.
- FastAPI backend.

The scheduling engine should remain reusable.

The migration may require changes to serialization, API contracts, and application integration, but it should not require rewriting the core algorithms.
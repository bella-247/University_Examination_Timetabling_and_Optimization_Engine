# Software Requirements Specification (SRS)

# University Examination Timetabling and Optimization System

**Version:** 1.0  
**Status:** Initial Design Baseline  
**Date:** December 16, 2026  
**Project Type:** Academic Software Engineering / Algorithm Design Project

---

# 1. Introduction

## 1.1 Purpose

The purpose of this project is to design and implement a software system that automatically generates and optimizes university examination timetables.

Manual examination scheduling is challenging because universities must coordinate multiple examinations, students, rooms, and available examination periods while avoiding scheduling conflicts and satisfying resource constraints.

The system will model the examination scheduling problem as a resource-constrained graph-coloring problem and use algorithmic techniques to generate valid timetables and improve their quality.

The initial scheduling solution will be generated using a room-aware implementation of the DSatur graph-coloring heuristic. Simulated Annealing will then attempt to improve the timetable by reducing violations of selected soft constraints.

The system will also implement First-Fit as a baseline algorithm to evaluate the effectiveness of DSatur and the improvement provided by Simulated Annealing.

The project is intended to demonstrate the practical application, implementation, analysis, and comparison of data structures, graph algorithms, and optimization techniques.

## 1.2 Project Objectives

The primary objectives are:

1. Develop a system that generates university examination timetables automatically.
2. Construct a weighted examination conflict graph from student enrollment information.
3. Implement a First-Fit baseline scheduling algorithm.
4. Implement a room-aware DSatur algorithm for generating initial feasible timetables.
5. Implement Simulated Annealing to improve timetable quality.
6. Ensure that generated timetables satisfy all defined hard constraints.
7. Implement an independent timetable validation mechanism.
8. Evaluate and compare the algorithms using measurable performance metrics.
9. Provide an interactive web interface for configuring, executing, visualizing, and exporting scheduling results.

## 1.3 Scope

The initial version will support:

- Multiple students, examinations, rooms, and examination timeslots.
- Student enrollment relationships.
- Examination duration restrictions.
- Examination-specific timeslot eligibility.
- Room capacity and availability restrictions.
- One room per examination.
- Examination conflict detection.
- Initial timetable generation using First-Fit and DSatur.
- Timetable optimization using Simulated Annealing.
- Hard-constraint validation.
- Soft-constraint evaluation.
- Algorithm performance comparison.
- Interactive timetable visualization.
- JSON input and JSON/CSV output.

### Out of Scope

The following capabilities are excluded from the initial version:

- Splitting one examination across multiple rooms.
- Assigning multiple examination rooms to one examination.
- Arbitrary examination start times within a timeslot.
- Automatic student enrollment management.
- Integration with university student information systems.
- User authentication and role-based access control.
- Distributed scheduling and cloud-based optimization.
- Real-time collaborative scheduling.
- Machine-learning-based scheduling.
- Automated institutional policy discovery.

These capabilities may be considered in future versions.

## 1.4 Definitions and Terminology

| Term | Definition |
|---|---|
| Examination | An assessment that must be scheduled. |
| Student | An individual enrolled in one or more examinations. |
| Room | A physical location where an examination takes place. |
| Timeslot | A fixed examination period on a particular date. |
| Conflict | A relationship between two examinations sharing at least one student. |
| Conflict graph | A graph representing examination conflicts. |
| Vertex | A graph node representing an examination. |
| Edge | A connection between two conflicting examinations. |
| Edge weight | Number of students shared by two conflicting examinations. |
| Graph coloring | Assigning colors to vertices so adjacent vertices have different colors. |
| DSatur | A graph-coloring heuristic that prioritizes vertices by saturation degree. |
| Simulated Annealing | A probabilistic optimization algorithm that occasionally accepts worse solutions to explore the search space. |
| Hard constraint | A condition that every valid timetable must satisfy. |
| Soft constraint | A scheduling preference that contributes to timetable quality. |
| Objective function | A mathematical function used to evaluate timetable quality. |
| Feasible solution | A timetable satisfying every hard constraint. |
| Neighborhood | A set of candidate solutions reachable through permitted modifications. |
| Baseline | A reference algorithm used for performance comparison. |

---

# 2. Overall System Description

## 2.1 Product Perspective

The system will be a standalone examination timetabling and optimization application.

It will use a layered architecture that separates the user interface, application services, domain models, and algorithmic implementation.

The core scheduling engine must remain independent of the user interface.

This separation will allow the system to use the same scheduling logic through a future interface such as React with a FastAPI backend without rewriting its algorithms.

## 2.2 User Characteristics

The primary users are:

- University personnel responsible for examination scheduling.
- Academic staff interested in generating and evaluating examination timetables.
- Students and evaluators reviewing the algorithmic implementation.
- Developers maintaining and extending the application.

Users are expected to have basic computer skills but are not required to understand graph theory or optimization algorithms.

## 2.3 Operating Environment

The initial application will run locally or on a compatible Python hosting environment.

Supported technologies:

| Component | Technology |
|---|---|
| Programming language | Python 3 |
| User interface | Streamlit |
| Data models and validation | Pydantic |
| Automated testing | pytest |
| Visualization | Plotly |
| Data analysis | pandas and NumPy, where useful |
| Dependency management | uv |
| Version control | Git |
| Input format | JSON |
| Output formats | JSON and CSV |

The Python version and dependency versions must be pinned in the project configuration.

The initial version does not require a database.

---

# 3. System Architecture

## 3.1 Architectural Overview

The system will follow a modular layered architecture.

```text
                  STREAMLIT UI
                       |
                       v
              APPLICATION SERVICES
                       |
          +------------+-------------+
          |            |             |
          v            v             v
      DOMAIN       ALGORITHMS    EVALUATION
      MODELS
          |            |             |
          v            v             v
      VALIDATION   SCHEDULING    REPORTING
          |            |
          v            v
       DATA       OPTIMIZATION
       LOADER
          |
          v
      EXPORTERS
```

The conceptual responsibilities are:

### Presentation Layer

Responsible for:

- Uploading input datasets.
- Displaying dataset information.
- Configuring algorithm parameters.
- Triggering scheduling and optimization.
- Displaying generated timetables.
- Visualizing evaluation results.
- Exporting generated results.

Technology: Streamlit.

### Application Layer

Responsible for coordinating system operations.

It will:

- Receive user requests.
- Invoke the appropriate scheduling algorithm.
- Coordinate validation and optimization.
- Return structured results to the presentation layer.

### Domain Layer

Contains the fundamental entities and scheduling rules:

- Student.
- Examination.
- Room.
- Timeslot.
- Timetable.
- Scheduling constraints.

### Algorithm Layer

Contains independent algorithm implementations:

- First-Fit.
- DSatur.
- Simulated Annealing.
- Candidate generation and neighborhood operations.

### Evaluation Layer

Responsible for:

- Calculating soft-constraint penalties.
- Measuring hard-constraint violations.
- Computing performance metrics.
- Comparing algorithms.
- Producing experiment summaries.

### Infrastructure Layer

Responsible for:

- Loading JSON datasets.
- Exporting JSON and CSV files.
- Managing application configuration and reproducibility information.

## 3.2 Architectural Rules

1. Core algorithms must not import Streamlit.
2. Domain models must not depend on UI components.
3. Algorithm implementations must operate on structured domain data.
4. Application services must coordinate operations without containing algorithm-specific implementation details.
5. Validation must be independent of the algorithm that generated a timetable.
6. Export functionality must not depend on Streamlit.
7. Algorithms must return structured results rather than relying on console output or interactive input.
8. Randomized algorithms must support configurable random seeds.

---

# 4. Functional Requirements

## 4.1 Input Management

### FR-01: JSON Dataset Upload

The system shall allow users to upload a JSON file containing students, examinations, rooms, and timeslots.

### FR-02: Dataset Validation

The system shall validate uploaded datasets before scheduling begins.

Validation shall detect:

- Missing required fields.
- Invalid data types.
- Duplicate identifiers.
- Invalid entity references.
- Invalid examination durations.
- Invalid room capacities.
- Invalid timeslot definitions.
- Invalid enrollment relationships.
- Invalid eligibility references.

The system shall display meaningful validation errors.

### FR-03: Sample Dataset

The system shall provide at least one sample dataset so users can explore the system without preparing their own input file.

### FR-04: Dataset Statistics

The system shall calculate and display:

- Number of students.
- Number of examinations.
- Number of rooms.
- Number of timeslots.
- Total student examination enrollments.
- Number of examination conflicts.
- Conflict graph density.

## 4.2 Conflict Graph

### FR-05: Conflict Graph Construction

The system shall construct an undirected weighted conflict graph.

Each examination shall be represented by one vertex.

An edge shall connect two examinations if at least one student is enrolled in both examinations.

The edge weight shall represent the number of students shared between the two examinations.

### FR-06: Conflict Graph Information

The system shall provide graph statistics, including:

- Number of vertices.
- Number of edges.
- Vertex degrees.
- Maximum degree.
- Average degree.
- Graph density.
- Edge weights.

### FR-07: Conflict Graph Visualization

The system should provide an interactive visualization of the conflict graph.

The visualization should make examination conflicts understandable without requiring users to interpret the underlying graph data structure.

## 4.3 Initial Timetable Generation

### FR-08: First-Fit Algorithm

The system shall implement a First-Fit baseline algorithm.

The algorithm shall:

1. Process examinations in stable input order.
2. Examine candidate timeslots in chronological input order.
3. Select the first timeslot and room combination satisfying all hard constraints.
4. Continue until every examination is assigned or no feasible assignment can be found.

First-Fit shall not use backtracking.

If it fails to generate a complete timetable, the system shall report that it failed to find a feasible schedule. It shall not claim that the underlying problem is mathematically infeasible.

### FR-09: DSatur Algorithm

The system shall implement a room-aware DSatur scheduling algorithm.

The algorithm shall:

1. Construct the examination conflict graph.
2. Select the unassigned examination with the highest saturation degree.
3. Break ties using the highest graph degree.
4. Break remaining ties using deterministic examination identifier ordering.
5. Generate feasible timeslot-room combinations.
6. Prefer assignments with lower incremental soft-constraint cost.
7. Prefer smaller suitable rooms when other assignment criteria are equal.
8. Backtrack when necessary, subject to a configurable search-node limit.

### FR-10: Saturation Degree

The saturation degree of an unassigned examination shall equal the number of distinct timeslots already assigned to its neighboring examinations.

\[
SD(v)=|\{color(u):u\in N(v),u\text{ assigned}\}|
\]

Edge weights shall not be added to the standard saturation-degree calculation.

### FR-11: Room-Aware Assignment

A room shall be considered feasible for an examination in a timeslot only when:

- Its capacity is sufficient.
- It is available during the timeslot.
- It is not already occupied during that timeslot.

An examination shall be assigned to exactly one room.

### FR-12: Bounded Backtracking

The DSatur constructor shall support bounded backtracking.

When an assignment leads to a dead end, the algorithm shall undo previous assignments and explore alternative feasible assignments.

The search-node limit shall be configurable.

The system shall distinguish:

- `SCHEDULED`: A complete feasible timetable was found.
- `INFEASIBLE`: The configured search exhausted the complete search space without finding a feasible timetable.
- `SEARCH_LIMIT_REACHED`: The search limit was reached before a solution was found.
- `INVALID_INPUT`: The dataset failed input validation.
- `ERROR`: An unexpected execution failure occurred.

The system shall never report mathematical infeasibility solely because a heuristic failed or a search limit was reached.

## 4.4 Timetable Optimization

### FR-13: Simulated Annealing

The system shall implement Simulated Annealing to optimize a feasible initial timetable.

The optimizer shall attempt to minimize the weighted soft-constraint objective function.

### FR-14: Initial Solution

Simulated Annealing shall receive a validated feasible timetable generated by DSatur.

The optimizer shall not begin with an invalid timetable.

### FR-15: Neighborhood Operations

The optimizer shall support two neighborhood operations:

**Single-examination move:**

Move one examination to another feasible timeslot and room.

**Two-examination swap:**

Exchange the timeslot assignments of two examinations and establish feasible room assignments for the resulting timetable.

### FR-16: Candidate Feasibility

The optimizer shall reject any candidate solution that violates a hard constraint.

Only feasible candidate solutions shall be considered for acceptance.

### FR-17: Acceptance Probability

For a candidate solution, the optimizer shall calculate:

\[
\Delta=C(S_{candidate})-C(S_{current})
\]

If:

\[
\Delta\leq0
\]

the candidate shall be accepted.

Otherwise, it shall be accepted with probability:

\[
P(accept)=e^{-\Delta/T}
\]

where \(T\) is the current temperature.

### FR-18: Cooling Schedule

The optimizer shall use geometric cooling:

\[
T_{next}=\alpha T_{current}
\]

where \(0<\alpha<1\).

### FR-19: Best Solution Preservation

The optimizer shall maintain:

- The current solution.
- The best feasible solution found.

The best solution shall only be replaced when a lower-cost feasible solution is discovered.

The optimizer shall return the best solution found, not necessarily the final current solution.

### FR-20: Optimization Configuration

The system shall allow users to configure:

- Initial temperature.
- Minimum temperature.
- Cooling rate.
- Iterations per temperature.
- Maximum iterations.
- Random seed.

The following shall be the initial defaults:

| Parameter | Default |
|---|---:|
| Initial temperature | 100 |
| Minimum temperature | 0.1 |
| Cooling rate | 0.95 |
| Iterations per temperature | 500 |
| Maximum iterations | 50,000 |

The optimizer shall validate configuration values before execution.

### FR-21: Optimization History

The system shall record optimization information, including:

- Iteration number.
- Current solution cost.
- Best solution cost.
- Current temperature.
- Number of accepted moves.
- Number of rejected infeasible candidates.

The system should display the best-so-far cost history.

## 4.5 Timetable Validation

### FR-22: Independent Hard-Constraint Validation

The system shall independently validate every generated and optimized timetable.

The validator shall not rely on assumptions made by First-Fit, DSatur, or Simulated Annealing.

### FR-23: Validation Report

The validator shall report:

- Whether the timetable is feasible.
- Number of hard-constraint violations.
- Type of each violation.
- Examination identifiers involved.
- Relevant timeslot or room identifiers.

A timetable shall only be marked feasible when every hard constraint is satisfied.

## 4.6 Evaluation and Comparison

### FR-24: Soft-Constraint Evaluation

The system shall calculate the soft-constraint penalties for a timetable.

### FR-25: Algorithm Comparison

The system shall compare:

1. First-Fit.
2. DSatur.
3. DSatur + Simulated Annealing.

### FR-26: Performance Metrics

The system shall calculate and report:

- Hard-constraint violations.
- Soft-constraint cost.
- Number of timeslots used.
- Execution time.
- Room utilization.
- Constructor search effort.
- SA iteration count.
- SA improvement percentage where defined.

### FR-27: Repeated Experiments

The system shall support repeated Simulated Annealing experiments using different random seeds.

The system should report:

- Mean final objective cost.
- Minimum final objective cost.
- Maximum final objective cost.
- Standard deviation.
- Mean execution time.

### FR-28: Result Visualization

The system shall provide visual comparisons using tables, charts, and timetable views.

### FR-29: Result Export

The system shall allow users to export generated timetables and evaluation results as JSON and CSV files.

---

# 5. Data Model and Input Specification

## 5.1 Input Structure

The input dataset shall contain:

- Metadata.
- Students.
- Examinations.
- Rooms.
- Timeslots.

The following JSON structure defines the initial input contract.

```json
{
  "metadata": {
    "institution": "AASTU",
    "academic_year": "2026/2027",
    "semester": "Semester 1"
  },
  "students": [
    {
      "id": "S001",
      "exam_ids": ["EX001", "EX002"]
    },
    {
      "id": "S002",
      "exam_ids": ["EX001", "EX003"]
    }
  ],
  "exams": [
    {
      "id": "EX001",
      "name": "Data Structures",
      "duration_minutes": 120,
      "eligible_slot_ids": null
    },
    {
      "id": "EX002",
      "name": "Database Systems",
      "duration_minutes": 90,
      "eligible_slot_ids": ["T001", "T002"]
    },
    {
      "id": "EX003",
      "name": "Operating Systems",
      "duration_minutes": 120,
      "eligible_slot_ids": null
    }
  ],
  "rooms": [
    {
      "id": "R001",
      "name": "Room A",
      "capacity": 60,
      "available_slot_ids": null
    },
    {
      "id": "R002",
      "name": "Room B",
      "capacity": 40,
      "available_slot_ids": ["T001", "T002"]
    }
  ],
  "timeslots": [
    {
      "id": "T001",
      "date": "2027-01-10",
      "start_time": "09:00",
      "end_time": "12:00"
    },
    {
      "id": "T002",
      "date": "2027-01-10",
      "start_time": "13:00",
      "end_time": "16:00"
    },
    {
      "id": "T003",
      "date": "2027-01-11",
      "start_time": "09:00",
      "end_time": "12:00"
    }
  ]
}
```

## 5.2 Entity Definitions

### Student

| Attribute | Type | Description |
|---|---|---|
| id | string | Unique student identifier |
| exam_ids | list[string] | Examinations in which the student is enrolled |

### Examination

| Attribute | Type | Description |
|---|---|---|
| id | string | Unique examination identifier |
| name | string | Examination name |
| duration_minutes | integer | Required examination duration |
| eligible_slot_ids | list[string] or null | Allowed timeslots |

### Room

| Attribute | Type | Description |
|---|---|---|
| id | string | Unique room identifier |
| name | string | Room name |
| capacity | integer | Maximum student capacity |
| available_slot_ids | list[string] or null | Available timeslots |

### Timeslot

| Attribute | Type | Description |
|---|---|---|
| id | string | Unique timeslot identifier |
| date | ISO date string | Examination date |
| start_time | HH:MM string | Timeslot start |
| end_time | HH:MM string | Timeslot end |

## 5.3 Input Semantics

1. Student enrollment records are the authoritative source of enrollment information.
2. The system shall derive examination enrollment counts and reverse enrollment mappings.
3. A null `eligible_slot_ids` means an examination may use any timeslot that satisfies the remaining constraints.
4. A null `available_slot_ids` means a room is available in every timeslot.
5. An empty eligibility or availability list means no timeslots are permitted.
6. All timeslots must be non-overlapping.
7. All examination durations must be positive.
8. All room capacities must be positive.
9. All entity identifiers must be unique within their respective entity types.
10. Every referenced identifier must exist.

The initial version will not accept manually supplied examination enrollment counts as an independent source of truth.

---

# 6. Scheduling Constraints

## 6.1 Hard Constraints

Every final timetable must satisfy all the following conditions.

### HC-01: Complete Assignment

Every examination must be assigned exactly once.

\[
\forall e\in Exams,\quad Assigned(e)=1
\]

### HC-02: No Student Conflicts

Two examinations sharing at least one student must not be assigned to the same timeslot.

\[
(u,v)\in E\Rightarrow Slot(u)\neq Slot(v)
\]

### HC-03: Room Capacity

The assigned room must accommodate the entire examination enrollment.

\[
Capacity(Room(e))\geq Enrollment(e)
\]

### HC-04: Room Availability

The assigned room must be available during the examination timeslot.

### HC-05: Room Exclusivity

A room must not host multiple examinations during the same timeslot.

### HC-06: Examination Duration

The examination duration must fit inside its assigned timeslot.

\[
Duration(e)\leq End(t)-Start(t)
\]

### HC-07: Examination Eligibility

The assigned timeslot must be included in the examination's permitted timeslots unless its eligibility field is null.

### HC-08: Valid Room Assignment

Every examination must have exactly one valid room assignment.

## 6.2 Soft Constraints

The initial objective function will use three soft constraints.

### SC-01: Consecutive Examinations

Discourage students from having examinations with little or no break between them.

For consecutive examinations \(i\) and \(j\) taken by student \(s\), define:

\[
gap(i,j)=Start(j)-End(i)
\]

If the gap is between zero and 30 minutes inclusive, apply a penalty of one.

\[
P_1(S)=
\sum_{s\in Students}
\sum_{\substack{(i,j)\in AdjacentExams(s)\\0\leq gap(i,j)\leq30}}
1
\]

The threshold shall be configurable, with 30 minutes as the initial default.

### SC-02: Excessive Examination Gaps

Discourage students from waiting excessively between consecutive examinations on the same day.

Initial acceptable gap:

\[
G_{\max}=120\text{ minutes}
\]

Penalty:

\[
P_2(S)=
\sum_{s\in Students}
\sum_{(i,j)\in AdjacentExams(s)}
\frac{\max(0,gap(i,j)-120)}{60}
\]

Only same-day consecutive examinations are included.

### SC-03: Daily Examination Load

Discourage students from taking more than two examinations on one day.

Let \(E(s,d)\) represent the number of examinations taken by student \(s\) on day \(d\).

\[
P_3(S)=
\sum_{s\in Students}
\sum_{d\in Days}
\max(0,E(s,d)-2)
\]

### 6.3 Combined Objective Function

The initial objective function is:

\[
\boxed{
C(S)=5P_1(S)+P_2(S)+3P_3(S)
}
\]

Lower cost represents a better timetable.

Initial weights:

- Consecutive examinations: 5.
- Excessive gaps: 1.
- Daily examination load: 3.

The weights and thresholds shall be configurable.

The system shall not include hard-constraint violations as ordinary soft penalties. Hard constraints must be enforced separately.

### 6.4 Room Utilization

Room utilization will initially be a reporting metric rather than part of the objective function.

\[
RoomUtilization=
\frac{\sum_e Enrollment(e)}
{\sum_e Capacity(AssignedRoom(e))}
\times100
\]

This metric measures the proportion of assigned room capacity used across all scheduled examinations.

---

# 7. Algorithm Specifications

## 7.1 Conflict Graph Construction

The conflict graph is an undirected weighted graph:

\[
G=(V,E,W)
\]

Where:

- \(V\) represents examinations.
- \(E\) represents student conflicts.
- \(W\) represents the number of shared students.

For examinations \(i\) and \(j\):

\[
w(i,j)=|Students(i)\cap Students(j)|
\]

An edge exists if:

\[
w(i,j)>0
\]

The graph implementation should use efficient adjacency structures and avoid unnecessary repeated enrollment comparisons.

## 7.2 First-Fit

First-Fit shall process examinations in input order.

For each examination:

1. Iterate through timeslots chronologically.
2. Check eligibility and duration.
3. Check whether any neighboring examination uses the timeslot.
4. Search for the smallest suitable available room.
5. Assign the examination to the first feasible combination.
6. Report failure if no feasible combination exists.

First-Fit shall not backtrack.

## 7.3 DSatur

The DSatur implementation shall use the following process:

1. Construct the conflict graph.
2. Initialize all examinations as unassigned.
3. Calculate saturation degrees.
4. Select the unassigned examination with maximum saturation degree.
5. Apply the defined tie-breaking rules.
6. Generate feasible timeslot-room combinations.
7. Order candidate assignments using incremental soft cost and room suitability.
8. Explore candidates using bounded backtracking.
9. Update the graph-coloring state and resource occupancy.
10. Continue until all examinations are assigned or the search terminates.

### Backtracking Requirements

The implementation shall:

- Record assignments made during the search.
- Undo all related graph and room occupancy changes when backtracking.
- Track search nodes.
- Respect a configurable search limit.
- Distinguish exhaustive infeasibility from search-limit exhaustion.

The algorithm must not claim to be an exact polynomial-time graph-coloring algorithm.

## 7.4 Simulated Annealing

The optimizer shall begin with a feasible DSatur timetable.

### Solution Representation

Each examination assignment shall contain:

- Examination identifier.
- Timeslot identifier.
- Room identifier.

### Neighborhood Operations

The optimizer shall support:

1. Reassigning one examination to another feasible timeslot-room combination.
2. Swapping the timeslot assignments of two examinations and finding valid room assignments for the resulting schedule.

### Candidate Evaluation

For every candidate:

1. Apply the proposed modification to an isolated candidate state.
2. Check affected hard constraints.
3. Reject infeasible candidates.
4. Calculate objective cost for feasible candidates.
5. Calculate the cost difference.
6. Apply the acceptance probability.
7. Update the current solution when accepted.
8. Update the best solution when improved.

The implementation should avoid mutating the best solution through shared mutable state.

### Cooling

\[
T_{next}=\alpha T_{current}
\]

### Acceptance

\[
P(accept)=
\begin{cases}
1 & \Delta\leq0\\
e^{-\Delta/T} & \Delta>0
\end{cases}
\]

### Termination

The optimizer shall terminate when:

- The minimum temperature is reached.
- The maximum iteration count is reached.
- Another explicitly configured termination condition is satisfied.

### Known Limitation

Feasible-only neighborhood operations may prevent the optimizer from reaching some feasible solutions because the chosen neighborhood may not connect the entire feasible search space.

The initial version will retain this design for simplicity and correctness. This limitation shall be documented and considered when interpreting experimental results.

---

# 8. User Interface Requirements

## 8.1 General Interface

The application shall provide an interactive Streamlit interface.

The interface shall be organized into understandable sections.

## 8.2 Dataset Management

Users shall be able to:

- Upload a JSON dataset.
- Load a sample dataset.
- View dataset statistics.
- View validation errors.
- Inspect student, examination, room, and timeslot information.

## 8.3 Algorithm Configuration

Users shall be able to:

- Select First-Fit or DSatur for initial scheduling.
- Configure the DSatur search-node limit.
- Enable or disable Simulated Annealing when a feasible DSatur timetable exists.
- Configure Simulated Annealing parameters.
- Specify a random seed.

## 8.4 Results Dashboard

The results interface should display:

- Scheduling status.
- Generated timetable.
- Assigned examination rooms.
- Hard-constraint validation results.
- Initial objective cost.
- Final objective cost.
- Optimization improvement.
- Execution time.
- Room utilization.

## 8.5 Visualization

The application should provide:

- Examination timetable views.
- Conflict graph visualization.
- Objective-cost comparison charts.
- Simulated Annealing progress charts.
- Room utilization charts.
- Algorithm comparison tables.

The UI must clearly distinguish the current SA cost from the best-so-far cost.

## 8.6 Export

Users shall be able to download:

- Timetable JSON.
- Timetable CSV.
- Evaluation report JSON or CSV.

---

# 9. Non-Functional Requirements

## 9.1 Correctness

All generated final timetables must be independently validated.

No timetable shall be reported as feasible if it violates a hard constraint.

## 9.2 Modularity

The system shall use modular components with clear responsibilities.

Algorithm implementations must remain independent of Streamlit.

## 9.3 Maintainability

The implementation shall:

- Follow Python conventions.
- Use meaningful naming.
- Include type annotations where appropriate.
- Separate domain logic from presentation logic.
- Avoid unnecessary duplication.
- Document complex algorithmic operations.

## 9.4 Reproducibility

Randomized operations must support explicit random seeds.

Given identical inputs, parameters, software environment, and random seed, the optimizer should produce reproducible results.

Deterministic tie-breaking must be used wherever practical.

## 9.5 Performance

The system should handle small and medium-sized academic scheduling datasets.

The initial version does not promise polynomial-time performance for the complete scheduling problem.

Execution time and memory usage should be measured during experiments.

## 9.6 Reliability

The system shall handle invalid inputs and algorithm failures gracefully.

A failed optimization must not destroy an already generated valid timetable.

## 9.7 Testability

The system shall support automated unit and integration tests.

Algorithm correctness must be tested independently of Streamlit.

## 9.8 Usability

The interface should provide meaningful error messages, understandable algorithm settings, and clear visual representations of generated timetables.

---

# 10. Evaluation and Experimental Methodology

## 10.1 Algorithms Under Evaluation

The evaluation shall compare:

1. First-Fit.
2. DSatur.
3. DSatur + Simulated Annealing.

All algorithms shall use the same datasets and hard-constraint definitions.

The algorithms will have different search strategies, which must be documented when interpreting comparisons.

## 10.2 Evaluation Metrics

| Metric | Description |
|---|---|
| Feasibility | Whether all hard constraints are satisfied |
| Soft cost | Weighted soft-constraint objective |
| Timeslots used | Number of distinct timeslots assigned |
| Execution time | Time required to execute the algorithm |
| Search nodes | Number of constructor search nodes explored |
| Room utilization | Assigned capacity utilization |
| SA iterations | Number of optimization iterations |
| Improvement | Reduction in objective cost |

### Improvement Percentage

\[
Improvement(\%)=
\frac{C_{initial}-C_{final}}{C_{initial}}\times100
\]

When the initial cost is zero, the percentage shall be reported as undefined rather than dividing by zero.

## 10.3 Experimental Procedure

For each dataset:

1. Run First-Fit.
2. Run DSatur.
3. Independently validate both results.
4. Record initial objective costs and execution times.
5. If DSatur produces a feasible timetable, execute Simulated Annealing using at least ten distinct random seeds.
6. Validate every optimized result.
7. Record final objective costs and optimization statistics.
8. Calculate summary statistics.
9. Compare results.

## 10.4 Statistical Reporting

For repeated Simulated Annealing experiments, report:

- Mean.
- Minimum.
- Maximum.
- Standard deviation.

Do not report only the best run.

## 10.5 Dataset Sources

The initial experiments shall use synthetic datasets with controlled properties.

The project may later incorporate established examination-timetabling benchmark datasets if their formats and constraints can be mapped appropriately to the system.

Any adaptation of an external benchmark must be documented.

## 10.6 Experimental Integrity

The system shall record:

- Dataset identifier.
- Algorithm name.
- Algorithm parameters.
- Random seed.
- Execution time.
- Feasibility status.
- Initial and final objective cost.
- Software environment where available.

Comparisons must use consistent datasets and clearly disclose differences in algorithmic search effort.

---

# 11. Testing Requirements

## 11.1 Unit Testing

The following components must have independent unit tests:

- Input validation.
- Enrollment mapping.
- Conflict graph construction.
- Edge-weight calculation.
- Saturation-degree calculation.
- First-Fit.
- DSatur.
- Backtracking and rollback.
- Room allocation.
- Objective-function calculation.
- Neighborhood generation.
- Simulated Annealing acceptance logic.
- Independent timetable validation.
- Export functionality.

## 11.2 Integration Testing

Integration tests shall verify:

- JSON upload and validation.
- Dataset loading and graph construction.
- DSatur scheduling and validation.
- DSatur and Simulated Annealing integration.
- Evaluation and reporting.
- Timetable export and reload.

## 11.3 Required Edge Cases

The test suite shall include:

1. No student conflicts.
2. All examinations mutually conflicting.
3. Multiple examinations sharing students.
4. Exams with different durations.
5. Rooms with insufficient capacity.
6. Rooms unavailable during certain timeslots.
7. Exams restricted to specific timeslots.
8. No feasible room for an examination.
9. More examinations than available timeslots.
10. A valid schedule requiring backtracking.
11. A search limit reached before finding a solution.
12. Invalid enrollment references.
13. Empty or malformed input datasets.
14. SA receiving a zero-cost initial solution.
15. SA rejecting infeasible candidates.
16. SA preserving the best solution.
17. Reproducibility using identical seeds.

## 11.4 Acceptance Criteria

The initial system will be considered functionally complete when:

- Valid JSON datasets can be loaded.
- Invalid datasets are rejected with useful errors.
- The conflict graph is constructed correctly.
- First-Fit can generate a schedule when its greedy choices permit one.
- DSatur can generate feasible schedules for supported test cases.
- DSatur correctly handles bounded backtracking.
- Simulated Annealing preserves hard constraints.
- The independent validator detects deliberately introduced violations.
- The objective function produces the expected penalties on hand-calculated examples.
- Algorithm comparisons produce consistent reports.
- Results can be visualized and exported.
- Automated tests pass.

The project does not require every arbitrary input dataset to produce a feasible schedule. Some instances may be infeasible or may exceed the configured search limit.

---

# 12. Proposed Project Structure

The project shall use a modular Python package structure.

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
│       │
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
│
├── docs/
│   ├── SRS.md
│   ├── architecture.md
│   ├── algorithms.md
│   └── experiments.md
│
├── pyproject.toml
├── uv.lock
├── .gitignore
└── README.md
```

The Streamlit interface uses the multipage `pages/` convention, with each page implementing one screen and `app.py` serving as the thin entry point. Uploaded datasets are written to `data/uploads/`, which holds runtime artifacts only and is excluded from version control.

The project shall be developed incrementally. Directories and modules should be introduced as their corresponding components are implemented, rather than creating a large number of empty files at the beginning.

---

# 13. Implementation Roadmap

The implementation shall proceed in controlled phases.

## Phase 1: Project Foundation

- Initialize the Python project.
- Configure uv and dependencies.
- Establish the package structure.
- Define domain models.
- Define input JSON schema.
- Implement input validation.
- Prepare sample datasets.

**Deliverable:** Validated examination scheduling input.

## Phase 2: Conflict Graph

- Build enrollment mappings.
- Construct the weighted conflict graph.
- Implement graph statistics.
- Test graph construction.
- Add graph visualization.

**Deliverable:** Correct conflict graph.

## Phase 3: Scheduling Algorithms

- Implement First-Fit.
- Implement saturation-degree calculation.
- Implement DSatur selection.
- Implement room-aware assignment.
- Implement bounded backtracking.
- Implement independent hard-constraint validation.

**Deliverable:** Initial timetable generation.

## Phase 4: Objective Function

- Implement consecutive-examination penalty.
- Implement excessive-gap penalty.
- Implement daily-load penalty.
- Combine penalties into the weighted objective function.
- Test calculations against manually verified examples.

**Deliverable:** Correct timetable quality evaluation.

## Phase 5: Simulated Annealing

- Implement candidate generation.
- Implement single-exam moves.
- Implement two-exam swaps.
- Implement feasibility checks.
- Implement acceptance probability.
- Implement geometric cooling.
- Implement best-solution tracking.
- Record optimization history.

**Deliverable:** Feasible timetable optimization.

## Phase 6: Experimental Evaluation

- Implement performance measurement.
- Compare First-Fit and DSatur.
- Run repeated SA experiments.
- Calculate summary statistics.
- Generate comparison reports.

**Deliverable:** Experimental evaluation results.

## Phase 7: Streamlit Interface

- Implement dataset upload.
- Display dataset statistics.
- Add algorithm configuration.
- Display generated timetables.
- Display optimization results.
- Add charts and graph visualization.
- Implement export functionality.

**Deliverable:** Complete interactive application.

## Phase 8: Final Verification and Documentation

- Run the complete test suite.
- Test realistic and edge-case datasets.
- Profile algorithm performance.
- Document limitations.
- Prepare algorithm explanations.
- Finalize project documentation.

**Deliverable:** Tested and documented project.

---

# 14. Risks and Limitations

## 14.1 Combinatorial Complexity

Examination timetabling is a computationally difficult combinatorial optimization problem.

The number of possible assignments can grow rapidly as examinations, timeslots, and rooms increase.

The system must therefore use heuristics and configurable search limits.

## 14.2 DSatur Limitations

DSatur is a heuristic and is not guaranteed to find a solution whenever one exists.

Bounded backtracking can improve its ability to find feasible solutions but may require substantial computational effort.

## 14.3 Simulated Annealing Limitations

Simulated Annealing does not guarantee a globally optimal timetable.

Its effectiveness depends on:

- Initial solution quality.
- Neighborhood design.
- Temperature schedule.
- Acceptance behavior.
- Objective-function design.
- Random seed.

## 14.4 Feasible Neighborhood Limitations

Rejecting all infeasible candidate moves preserves timetable validity but may restrict the reachable solution space.

This limitation must be considered in future improvements.

## 14.5 Objective-Function Limitations

The initial soft constraints and weights represent a simplified scheduling policy.

Actual university examination policies may require additional constraints and different priorities.

## 14.6 Room Allocation Limitations

The initial version assumes exactly one room per examination.

This may prevent the system from scheduling an examination whose enrollment exceeds every available room's capacity, even if splitting the examination across multiple rooms would otherwise be possible.

This is an intentional initial scope restriction.

---

# 15. Instructions for AI-Assisted Development

An AI coding assistant may be used to support implementation, debugging, testing, and documentation.

However, the following requirements must be followed.

## 15.1 Incremental Implementation

The assistant shall implement the project one phase at a time.

It must not generate the entire application in one operation.

Each phase should have:

- A clear implementation goal.
- Relevant source files.
- Tests.
- A brief explanation of design decisions.
- Verification that the implementation works.

## 15.2 Algorithmic Integrity

The assistant must implement the actual algorithms specified in this document.

It must not silently replace DSatur or Simulated Annealing with an external optimization library.

External libraries may be used for visualization, data handling, testing, and supporting infrastructure, but the core algorithms must be implemented by the project.

## 15.3 Explain Before Complex Implementation

Before implementing a major algorithmic component, the assistant should explain:

- The problem being solved.
- The data structures required.
- The algorithm's operation.
- The important design decisions.
- The expected complexity and limitations.

## 15.4 Testing

Every major component must include appropriate automated tests.

The assistant must not claim that an algorithm is correct merely because it executes successfully.

## 15.5 Avoid Unnecessary Complexity

The assistant must not introduce:

- Unnecessary frameworks.
- Premature microservices.
- Unnecessary databases.
- Unnecessary abstractions.
- Unrequested AI or machine-learning functionality.

The implementation should prioritize correctness, understandability, modularity, and measurable performance.

## 15.6 Requirements Integrity

The assistant must not silently modify the project's established requirements.

If an implementation problem requires changing an algorithm, constraint, or architecture decision, it must explain the issue and propose a change before treating the new design as authoritative.

---

# 16. Future Enhancements

Potential future capabilities include:

- Multiple rooms per examination.
- Advanced room allocation and capacity optimization.
- More sophisticated graph-coloring heuristics.
- Alternative metaheuristics such as Tabu Search or Genetic Algorithms.
- Additional student and institutional soft constraints.
- More advanced neighborhood operations.
- Improved search strategies and constraint propagation.
- Benchmark dataset integration.
- Persistent scheduling history.
- React and TypeScript frontend with FastAPI backend.
- Multi-user scheduling and approval workflows.

These enhancements are not part of the initial implementation requirements.

---

# 17. Final Design Statement

The University Examination Timetabling and Optimization System will implement a resource-constrained examination scheduling solution using graph theory and metaheuristic optimization.

The initial scheduling pipeline will consist of:

1. Validating examination scheduling data.
2. Constructing a weighted examination conflict graph.
3. Generating an initial timetable using First-Fit or room-aware DSatur.
4. Independently validating the generated timetable.
5. Improving a feasible DSatur timetable using Simulated Annealing.
6. Independently validating the optimized timetable.
7. Evaluating and comparing the algorithms.
8. Visualizing and exporting the results.

The primary algorithmic objective is to demonstrate how graph-coloring heuristics and metaheuristic optimization can be combined to address a practical resource-constrained scheduling problem.

The system will prioritize correctness, algorithmic transparency, reproducibility, modularity, and measurable experimental results.


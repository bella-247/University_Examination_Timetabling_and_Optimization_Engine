# 1. Introduction and Scope

## 1.1 Project Name

**University Examination Timetabling and Optimization System**

## 1.2 Purpose

The purpose of this project is to design and implement a system that automatically generates and optimizes university examination timetables.

Examination scheduling requires coordinating students, examinations, rooms, and available examination periods while satisfying resource restrictions and avoiding student conflicts.

The system will model examination scheduling as a resource-constrained graph-coloring problem and use heuristic and metaheuristic algorithms to generate and improve timetables.

## 1.3 Problem Statement

Manual examination scheduling can become difficult as the number of examinations, students, and available rooms increases.

The scheduling process must ensure that:

- A student is not assigned overlapping examinations.
- Every examination is assigned a suitable room.
- Room capacities are sufficient.
- Examination durations fit available timeslots.
- Room and examination availability restrictions are respected.
- Student examination schedules are reasonably distributed.

Finding a valid schedule is not sufficient by itself. The system should also attempt to improve timetable quality by reducing undesirable student schedules.

## 1.4 Project Objectives

1. Automatically generate examination timetables.
2. Construct a weighted examination conflict graph.
3. Implement First-Fit as a baseline.
4. Implement room-aware DSatur for initial scheduling.
5. Implement bounded backtracking to explore alternative assignments.
6. Implement Simulated Annealing to improve timetable quality.
7. Enforce and independently validate hard constraints.
8. Measure and compare algorithm performance.
9. Provide an interactive interface for scheduling and evaluation.
10. Produce reproducible experimental results.

## 1.5 Project Scope

The initial version supports:

- Multiple students and examinations.
- Student-to-examination enrollment relationships.
- Multiple examination rooms.
- Room capacities and availability.
- Fixed examination timeslots.
- Examination durations.
- Examination-specific timeslot eligibility.
- One room per examination.
- Conflict graph construction.
- First-Fit and DSatur scheduling.
- Bounded backtracking.
- Simulated Annealing optimization.
- Hard-constraint validation.
- Soft-constraint evaluation.
- Algorithm comparison.
- Timetable visualization.
- JSON and CSV export.

## 1.6 Out of Scope

The initial version will not support:

- Splitting an examination across multiple rooms.
- Assigning multiple rooms to one examination.
- Arbitrary examination start times.
- Student enrollment management.
- Integration with university information systems.
- Authentication and role-based access control.
- Distributed scheduling.
- Real-time collaboration.
- Machine-learning-based scheduling.
- Automatic discovery of university examination policies.

## 1.7 Definitions

| Term | Definition |
|---|---|
| Examination | An assessment that must be scheduled |
| Student | An individual enrolled in examinations |
| Room | A physical examination location |
| Timeslot | A fixed examination period on a particular date |
| Conflict | Two examinations sharing at least one student |
| Conflict graph | A graph representing examination conflicts |
| Vertex | A graph node representing an examination |
| Edge | A connection between conflicting examinations |
| Edge weight | Number of students shared by two examinations |
| Hard constraint | A condition every valid timetable must satisfy |
| Soft constraint | A scheduling preference used to evaluate quality |
| Feasible timetable | A timetable satisfying all hard constraints |
| Objective function | A function measuring timetable quality |
| Neighborhood | Candidate solutions reachable through permitted modifications |

## 1.8 Project Success

The project will be considered successful when it can:

- Load and validate supported datasets.
- Construct the correct conflict graph.
- Generate valid timetables for supported test instances.
- Improve feasible timetables using Simulated Annealing.
- Independently detect hard-constraint violations.
- Compare the implemented algorithms.
- Present and export scheduling results.
- Demonstrate correctness through automated tests and experiments.
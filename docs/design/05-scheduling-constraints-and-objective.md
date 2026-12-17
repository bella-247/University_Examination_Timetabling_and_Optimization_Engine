# 5. Scheduling Constraints and Objective Function

## 5.1 Overview

The scheduling problem contains two categories of constraints:

- Hard constraints determine whether a timetable is valid.
- Soft constraints determine the quality of a valid timetable.

The optimizer must never sacrifice a hard constraint to improve the soft-constraint objective.

## 5.2 Hard Constraints

### HC-01: Complete Assignment

Every examination must be scheduled exactly once.

\[
\forall e\in Exams,\quad Assigned(e)=1
\]

### HC-02: No Student Conflicts

Two examinations sharing at least one student cannot use the same timeslot.

\[
(i,j)\in E\Rightarrow Slot(i)\neq Slot(j)
\]

### HC-03: Room Capacity

The assigned room must accommodate the entire examination enrollment.

\[
Capacity(Room(e))\geq Enrollment(e)
\]

### HC-04: Room Availability

The assigned room must be available during the assigned timeslot.

### HC-05: Room Exclusivity

A room may host at most one examination in a timeslot.

### HC-06: Examination Duration

An examination must fit within its assigned timeslot.

\[
Duration(e)\leq End(t)-Start(t)
\]

### HC-07: Examination Eligibility

An examination must use an eligible timeslot unless its eligibility field is null.

### HC-08: Valid Room Assignment

Every examination must have exactly one valid room assignment.

## 5.3 Soft Constraints

The initial objective function contains three soft constraints.

All thresholds and weights shall be configurable.

### SC-01: Consecutive Examinations

Discourage students from taking examinations with insufficient breaks.

For consecutive examinations \(i\) and \(j\) taken by student \(s\):

\[
gap(i,j)=Start(j)-End(i)
\]

Initial threshold:

\[
G_{min}=30\text{ minutes}
\]

If the gap is between zero and 30 minutes inclusive, the pair contributes one penalty.

\[
P_1(S)=
\sum_{s\in Students}
\sum_{\substack{(i,j)\in AdjacentExams(s)\\0\leq gap(i,j)\leq30}}
1
\]

Only consecutive examinations in chronological order are considered.

### SC-02: Excessive Gaps

Discourage students from waiting excessively between examinations on the same day.

Initial acceptable maximum gap:

\[
G_{max}=120\text{ minutes}
\]

Penalty:

\[
P_2(S)=
\sum_{s\in Students}
\sum_{(i,j)\in AdjacentExams(s)}
\frac{\max(0,gap(i,j)-120)}{60}
\]

The gap is measured in minutes, and the penalty is measured in hours.

Only consecutive examinations on the same day are considered.

Overnight intervals are not penalized.

### SC-03: Daily Examination Load

Discourage students from taking more than two examinations on the same day.

Let \(E(s,d)\) be the number of examinations taken by student \(s\) on day \(d\).

\[
P_3(S)=
\sum_{s\in Students}
\sum_{d\in Days}
\max(0,E(s,d)-2)
\]

| Examinations per day | Penalty |
|---:|---:|
| 1 | 0 |
| 2 | 0 |
| 3 | 1 |
| 4 | 2 |
| 5 | 3 |

## 5.4 Combined Objective Function

The initial objective function is:

\[
\boxed{C(S)=5P_1(S)+P_2(S)+3P_3(S)}
\]

Lower cost represents a better timetable.

| Penalty | Initial weight |
|---|---:|
| Consecutive examinations | 5 |
| Excessive gaps | 1 |
| Daily examination load | 3 |

These are experimental starting values, not universal institutional priorities.

## 5.5 Objective Function Requirements

The objective function shall:

- Accept a timetable and relevant domain data.
- Calculate each penalty independently.
- Return the combined objective cost.
- Use configurable weights and thresholds.
- Produce deterministic results for identical inputs.
- Be tested against manually calculated examples.

The objective function must not silently include hard-constraint violations.

## 5.6 Room Utilization

Room utilization is initially a reporting metric.

\[
U=
\frac{\sum_e Enrollment(e)}
{\sum_e Capacity(AssignedRoom(e))}
\times100
\]

The metric measures total assigned room capacity usage.

It is not initially part of the Simulated Annealing objective.

## 5.7 Example

Suppose a timetable has:

- \(P_1=2\) consecutive-exam penalties.
- \(P_2=3\) excessive-gap penalty units.
- \(P_3=1\) daily-load penalty.

Then:

\[
C(S)=5(2)+1(3)+3(1)
\]

\[
C(S)=16
\]

The resulting timetable has a soft-constraint cost of 16.

This does not imply that it is feasible. Hard constraints must be validated separately.
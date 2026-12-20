from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from types import MappingProxyType
from typing import TYPE_CHECKING, Mapping

from scheduler.domain.dataset import Dataset

if TYPE_CHECKING:
    from scheduler.preparation.enrollment_index import EnrollmentIndex


@dataclass(frozen=True)
class ConflictGraph:
    exam_ids: tuple[str, ...]
    adjacency: Mapping[str, Mapping[str, int]]

    def __post_init__(self) -> None:
        frozen_adjacency = {
            exam_id: MappingProxyType(dict(neighbors))
            for exam_id, neighbors in self.adjacency.items()
        }
        object.__setattr__(self, "adjacency", MappingProxyType(frozen_adjacency))

    def neighbors(self, exam_id: str) -> Mapping[str, int]:
        return self.adjacency.get(exam_id, MappingProxyType({}))

    def weight(self, first_exam_id: str, second_exam_id: str) -> int:
        if first_exam_id == second_exam_id:
            return 0
        return self.adjacency.get(first_exam_id, {}).get(second_exam_id, 0)

    def degree(self, exam_id: str) -> int:
        return len(self.adjacency.get(exam_id, {}))

    @property
    def vertex_count(self) -> int:
        return len(self.exam_ids)

    @property
    def edge_count(self) -> int:
        return sum(self.degree(exam_id) for exam_id in self.exam_ids) // 2

    @property
    def edge_weights(self) -> Mapping[tuple[str, str], int]:
        weights: dict[tuple[str, str], int] = {}
        for exam_id in self.exam_ids:
            for neighbor_id, weight in self.adjacency.get(exam_id, {}).items():
                if exam_id < neighbor_id:
                    weights[(exam_id, neighbor_id)] = weight
        return MappingProxyType(weights)

    @property
    def density(self) -> float:
        if self.vertex_count < 2:
            return 0.0
        return (2 * self.edge_count) / (self.vertex_count * (self.vertex_count - 1))

    @property
    def degrees(self) -> Mapping[str, int]:
        return MappingProxyType(
            {exam_id: self.degree(exam_id) for exam_id in self.exam_ids}
        )


def build_conflict_graph(
    dataset: Dataset,
    enrollment_index: EnrollmentIndex | None = None,
) -> ConflictGraph:
    if enrollment_index is None:
        from scheduler.preparation.enrollment_index import (
            build_enrollment_index,
        )

        index = build_enrollment_index(dataset)
    else:
        index = enrollment_index
    exam_ids = tuple(examination.id for examination in dataset.examinations)
    exam_id_set = set(exam_ids)
    weights: dict[tuple[str, str], int] = {}

    for student_id in sorted(index.student_to_exams):
        enrolled = sorted(
            exam_id
            for exam_id in index.exams_for_student(student_id)
            if exam_id in exam_id_set
        )
        for first_exam_id, second_exam_id in combinations(enrolled, 2):
            pair = (
                (first_exam_id, second_exam_id)
                if first_exam_id < second_exam_id
                else (second_exam_id, first_exam_id)
            )
            weights[pair] = weights.get(pair, 0) + 1

    adjacency: dict[str, dict[str, int]] = {exam_id: {} for exam_id in exam_ids}
    for (first_exam_id, second_exam_id), weight in weights.items():
        adjacency[first_exam_id][second_exam_id] = weight
        adjacency[second_exam_id][first_exam_id] = weight

    return ConflictGraph(exam_ids=exam_ids, adjacency=adjacency)

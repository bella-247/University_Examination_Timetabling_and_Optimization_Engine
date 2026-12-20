from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

from scheduler.graph.conflict_graph import ConflictGraph


@dataclass(frozen=True)
class GraphMetrics:
    vertex_count: int
    edge_count: int
    density: float
    degrees: Mapping[str, int]
    average_degree: float
    minimum_degree: int
    maximum_degree: int
    maximum_edge_weight: int
    average_edge_weight: float
    total_edge_weight: int
    connected_components: int

    def __post_init__(self) -> None:
        object.__setattr__(self, "degrees", MappingProxyType(dict(self.degrees)))


def count_connected_components(graph: ConflictGraph) -> int:
    visited: set[str] = set()
    components = 0

    for exam_id in graph.exam_ids:
        if exam_id in visited:
            continue
        components += 1
        stack = [exam_id]
        visited.add(exam_id)
        while stack:
            current = stack.pop()
            for neighbor_id in graph.adjacency.get(current, {}):
                if neighbor_id not in visited:
                    visited.add(neighbor_id)
                    stack.append(neighbor_id)

    return components


def compute_graph_metrics(graph: ConflictGraph) -> GraphMetrics:
    degrees = {exam_id: graph.degree(exam_id) for exam_id in graph.exam_ids}
    weights = list(graph.edge_weights.values())
    total_weight = sum(weights)
    vertex_count = graph.vertex_count

    return GraphMetrics(
        vertex_count=vertex_count,
        edge_count=graph.edge_count,
        density=graph.density,
        degrees=degrees,
        average_degree=(
            sum(degrees.values()) / vertex_count if vertex_count else 0.0
        ),
        minimum_degree=min(degrees.values()) if degrees else 0,
        maximum_degree=max(degrees.values()) if degrees else 0,
        maximum_edge_weight=max(weights) if weights else 0,
        average_edge_weight=(
            total_weight / len(weights) if weights else 0.0
        ),
        total_edge_weight=total_weight,
        connected_components=count_connected_components(graph),
    )

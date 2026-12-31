from collections import deque

from scheduler.domain.dataset import Dataset


class DatasetUndoStack:
    """Bounded LIFO history for functional dataset edits.

    The dataset editor creates new collections and replaces changed models
    instead of mutating the previous dataset. History can therefore retain
    previous dataset versions while unchanged collections remain shared.
    Push and pop are O(1).
    """

    def __init__(self, max_depth: int = 20) -> None:
        if max_depth < 1:
            raise ValueError("Undo stack depth must be positive.")
        self._items: deque[Dataset] = deque(maxlen=max_depth)

    def push(self, dataset: Dataset) -> None:
        self._items.append(dataset)

    def pop(self) -> Dataset | None:
        if not self._items:
            return None
        return self._items.pop()

    def peek(self) -> Dataset | None:
        if not self._items:
            return None
        return self._items[-1]

    def clear(self) -> None:
        self._items.clear()

    def is_empty(self) -> bool:
        return not self._items

    def __len__(self) -> int:
        return len(self._items)

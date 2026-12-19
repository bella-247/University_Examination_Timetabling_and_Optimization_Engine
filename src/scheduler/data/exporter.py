import json
from pathlib import Path

from scheduler.domain.dataset import Dataset


def export_dataset(
    dataset: Dataset,
    file_path: str | Path,
) -> Path:
    """
    Export a dataset to a JSON file.

    Time Complexity: O(n)
    Space Complexity: O(n)

    Where n is the size of the serialized dataset.
    """
    path = Path(file_path)

    path.parent.mkdir(parents=True, exist_ok=True)

    data = dataset.model_dump(mode="json")

    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)

    return path
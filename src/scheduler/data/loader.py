import json
from pathlib import Path

from scheduler.data.validator import validate_dataset
from scheduler.domain.dataset import Dataset


def load_dataset(file_path: str | Path) -> Dataset:
    """
    Load and validate a dataset from a JSON file.

    Time Complexity: O(n)
    Space Complexity: O(n)

    Where n is the size of the JSON dataset.
    """
    path = Path(file_path)

    try:
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)

    except FileNotFoundError as error:
        raise FileNotFoundError(
            f"Dataset file not found: '{path}'."
        ) from error

    except json.JSONDecodeError as error:
        raise ValueError(
            f"Invalid JSON in dataset file '{path}': {error.msg}."
        ) from error

    dataset = Dataset.model_validate(data)

    return validate_dataset(dataset)
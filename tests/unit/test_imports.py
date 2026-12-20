import os
import subprocess
import sys
from pathlib import Path


def test_graph_package_imports_without_preparation_cycle():
    project_root = Path(__file__).resolve().parents[2]
    python_path = os.pathsep.join(
        filter(
            None,
            [
                str(project_root / "src"),
                os.environ.get("PYTHONPATH", ""),
            ],
        )
    )
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "from scheduler.graph import compute_graph_metrics",
        ],
        cwd=project_root,
        env={**os.environ, "PYTHONPATH": python_path},
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr

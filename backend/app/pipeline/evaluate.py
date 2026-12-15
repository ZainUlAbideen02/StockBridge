from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)


def evaluate_baseline(
    pipeline: Any,
    test_frame,
    feature_names: list[str],
) -> dict:
    actual = test_frame["target"]
    predicted = pipeline.predict(test_frame[feature_names])
    matrix = confusion_matrix(actual, predicted, labels=[0, 1]).tolist()
    return {
        "accuracy": float(accuracy_score(actual, predicted)),
        "precision": float(precision_score(actual, predicted, zero_division=0)),
        "recall": float(recall_score(actual, predicted, zero_division=0)),
        "f1": float(f1_score(actual, predicted, zero_division=0)),
        "confusion_matrix": matrix,
        "test_rows": int(len(test_frame)),
        "split_method": "chronological 80/20 split",
    }


def save_evaluation(
    evaluation: dict,
    *,
    artifact_dir: str | Path = "artifacts/sell_through",
    version: str = "v1",
) -> Path:
    artifact_path = Path(artifact_dir)
    artifact_path.mkdir(parents=True, exist_ok=True)
    output = artifact_path / f"evaluation_{version}.json"
    output.write_text(json.dumps(evaluation, indent=2), encoding="utf-8")
    return output

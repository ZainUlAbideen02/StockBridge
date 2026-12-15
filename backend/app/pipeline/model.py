from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from app.pipeline.features import FEATURE_NAMES

MODEL_ARTIFACT_VERSION = "v1"


def train_baseline_model(
    dataset: pd.DataFrame,
    *,
    artifact_dir: str | Path = "artifacts/sell_through",
    source_metadata: dict[str, Any] | None = None,
    cleaning_report: dict[str, Any] | None = None,
) -> tuple[Pipeline, dict[str, Any]]:
    if set(FEATURE_NAMES).difference(dataset.columns):
        raise ValueError("Dataset does not contain the stable sell-through feature columns")
    if dataset["target"].nunique() < 2:
        raise ValueError("Training data needs both sell-through target classes")

    ordered = dataset.sort_values(["snapshot_date", "product_id"]).reset_index(drop=True)
    snapshot_dates = sorted(ordered["snapshot_date"].unique())
    if len(snapshot_dates) < 2:
        raise ValueError("Fixture or dataset is too small for a time-aware train/test split")
    split_at = max(1, int(len(snapshot_dates) * 0.8))
    split_at = min(split_at, len(snapshot_dates) - 1)
    train_cutoff = snapshot_dates[split_at - 1]
    train_dates = snapshot_dates[:split_at]
    test_dates = snapshot_dates[split_at:]
    train = ordered.loc[ordered["snapshot_date"].isin(train_dates)].copy()
    test = ordered.loc[ordered["snapshot_date"].isin(test_dates)].copy()
    if train["target"].nunique() < 2:
        raise ValueError("Training split needs both target classes")

    pipeline = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            (
                "classifier",
                LogisticRegression(random_state=42, max_iter=1000),
            ),
        ]
    )
    pipeline.fit(train[FEATURE_NAMES], train["target"])

    artifact_path = Path(artifact_dir)
    artifact_path.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "pipeline": pipeline,
            "feature_names": FEATURE_NAMES,
            "target_definition": (
                "1 if the product appears in any transaction inside "
                "the selected 30-day window after the feature cutoff"
            ),
            "source_metadata": source_metadata or {},
            "cleaning_report": cleaning_report or {},
            "train_snapshot_cutoff": str(train_cutoff),
            "test_snapshot_dates": [str(value) for value in test_dates],
        },
        artifact_path / f"sell_through_{MODEL_ARTIFACT_VERSION}.joblib",
    )
    model_context = {
        "train": train,
        "test": test,
        "pipeline": pipeline,
        "feature_names": list(FEATURE_NAMES),
    }
    return pipeline, model_context


def predict_sell_through(
    artifact_path: str | Path,
    features: pd.DataFrame,
) -> list[int]:
    artifact = joblib.load(artifact_path)
    feature_names = artifact["feature_names"]
    if list(features.columns) != feature_names:
        raise ValueError("Inference feature columns and order do not match the saved model")
    predictions = artifact["pipeline"].predict(features[feature_names])
    return [int(value) for value in predictions]

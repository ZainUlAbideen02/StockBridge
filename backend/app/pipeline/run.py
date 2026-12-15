from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from app.pipeline.clean import clean_transactions
from app.pipeline.evaluate import evaluate_baseline, save_evaluation
from app.pipeline.features import build_feature_dataset
from app.pipeline.gather import gather_transactions
from app.pipeline.model import train_baseline_model


def run_pipeline(
    source: str,
    artifact_dir: str = "artifacts/sell_through",
    sell_through_window_days: int = 30,
) -> dict:
    source_path = Path(source)
    if not source_path.is_file():
        raise FileNotFoundError(
            f"Transaction source not found: {source_path}. "
            "Download the UCI Online Retail II CSV/XLSX file locally first."
        )

    frame, metadata = gather_transactions(
        source_path,
        dataset_version="uci-online-retail-ii",
    )
    cleaned, cleaning_report = clean_transactions(frame)
    if cleaned.empty:
        raise ValueError("No valid transactions remain after cleaning")

    cutoff = cleaned["timestamp"].quantile(0.5)
    if not isinstance(cutoff, pd.Timestamp):
        cutoff = pd.Timestamp(cutoff)
    dataset = build_feature_dataset(
        cleaned,
        feature_cutoff=cutoff,
        sell_through_window_days=sell_through_window_days,
    )
    if len(dataset) < 2 or dataset["target"].nunique() < 2:
        raise ValueError(
            "Not enough fixture/data variation to train both sell-through target classes"
        )

    pipeline, context = train_baseline_model(dataset, artifact_dir=artifact_dir)
    evaluation = evaluate_baseline(
        pipeline,
        context["test"],
        context["feature_names"],
    )
    evaluation_path = save_evaluation(evaluation, artifact_dir=artifact_dir)

    report = {
        "metadata": metadata,
        "cleaning": cleaning_report.to_dict(),
        "feature_cutoff": cutoff.isoformat(),
        "sell_through_window_days": sell_through_window_days,
        "target_definition": (
            "1 if a product appears in at least one valid transaction "
            "inside the future window; otherwise 0"
        ),
        "evaluation": evaluation,
        "evaluation_artifact": str(evaluation_path),
    }
    print(json.dumps(report, indent=2, default=str))
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Train the StockBridge sell-through baseline")
    parser.add_argument("--source", required=True, help="Local UCI CSV or XLSX path")
    parser.add_argument(
        "--artifact-dir",
        default="artifacts/sell_through",
        help="Gitignored artifact output directory",
    )
    parser.add_argument("--window-days", type=int, default=30)
    arguments = parser.parse_args()
    run_pipeline(arguments.source, arguments.artifact_dir, arguments.window_days)


if __name__ == "__main__":
    main()

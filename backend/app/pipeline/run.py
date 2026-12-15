from __future__ import annotations

import argparse
import hashlib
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

    sha256 = hashlib.sha256(source_path.read_bytes()).hexdigest()
    metadata["sha256"] = sha256
    metadata["file_size_bytes"] = source_path.stat().st_size
    metadata["license"] = "CC BY 4.0"

    start = cleaned["timestamp"].min()
    end = cleaned["timestamp"].max()
    latest_possible = end - pd.Timedelta(days=sell_through_window_days)
    if latest_possible <= start:
        latest_possible = end
    fractions = [0.2, 0.35, 0.5, 0.65, 0.8]
    span = latest_possible - start
    snapshot_dates = [
        pd.Timestamp(start + span * fraction)
        for fraction in fractions
    ]
    snapshot_dates = list(dict.fromkeys(snapshot_dates))

    datasets = [
        build_feature_dataset(
            cleaned,
            feature_cutoff=cutoff,
            sell_through_window_days=sell_through_window_days,
        )
        for cutoff in snapshot_dates
    ]
    dataset = pd.concat(datasets, ignore_index=True)
    dataset = dataset.dropna(subset=["target"]).reset_index(drop=True)
    if len(dataset) < 2 or dataset["target"].nunique() < 2:
        raise ValueError(
            "Not enough fixture/data variation to train both sell-through target classes"
        )

    pipeline, context = train_baseline_model(
        dataset,
        artifact_dir=artifact_dir,
        source_metadata=metadata,
        cleaning_report=cleaning_report.to_dict(),
    )
    evaluation = evaluate_baseline(
        pipeline,
        context["test"],
        context["feature_names"],
    )
    evaluation["source_metadata"] = metadata
    evaluation["cleaning_report"] = cleaning_report.to_dict()
    evaluation["snapshot_dates"] = [cutoff.isoformat() for cutoff in snapshot_dates]
    evaluation["train_snapshot_dates"] = [
        str(value)
        for value in sorted(dataset["snapshot_date"].unique())[
            : max(1, int(len(dataset["snapshot_date"].unique()) * 0.8))
        ]
    ]
    evaluation_path = save_evaluation(evaluation, artifact_dir=artifact_dir)

    artifact_path = Path(artifact_dir)
    (artifact_path / "feature_metadata_v1.json").write_text(
        json.dumps(
            {
                "feature_names": context["feature_names"],
                "snapshot_dates": [str(value) for value in snapshot_dates],
                "sell_through_window_days": sell_through_window_days,
                "cutoff_policy": "Features use only transactions timestamp <= snapshot cutoff",
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (artifact_path / "cleaning_report_v1.json").write_text(
        json.dumps(cleaning_report.to_dict(), indent=2),
        encoding="utf-8",
    )
    (artifact_path / "source_metadata_v1.json").write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8",
    )

    report = {
        "metadata": metadata,
        "cleaning": cleaning_report.to_dict(),
        "snapshot_dates": [cutoff.isoformat() for cutoff in snapshot_dates],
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

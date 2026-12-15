from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

COLUMN_ALIASES = {
    "transaction_id": ("Invoice", "InvoiceNo", "invoice", "transaction_id"),
    "product_id": ("StockCode", "ProductID", "product_id", "stock_code"),
    "description": ("Description", "description", "product_name"),
    "timestamp": ("InvoiceDate", "Date", "timestamp", "invoice_date"),
    "quantity": ("Quantity", "quantity", "qty"),
    "price": ("Price", "UnitPrice", "price", "unit_price"),
    "category": ("Category", "category", "product_category"),
}


def gather_transactions(
    source_path: str | Path,
    *,
    dataset_version: str = "local-fixture",
) -> tuple[pd.DataFrame, dict[str, Any]]:
    source = Path(source_path)
    if not source.exists():
        raise FileNotFoundError(f"Transaction source does not exist: {source}")

    suffix = source.suffix.lower()
    if suffix == ".csv":
        frame = pd.read_csv(source)
    elif suffix in {".xls", ".xlsx"}:
        sheets = pd.read_excel(source, sheet_name=None)
        frame = pd.concat(
            [sheet.copy() for sheet in sheets.values()],
            ignore_index=True,
        )
    else:
        raise ValueError("Transaction source must be a CSV or Excel file")

    frame = frame.copy()
    canonical: dict[str, str] = {}
    for required_name in ("transaction_id", "product_id", "timestamp", "quantity", "price"):
        for alias in COLUMN_ALIASES[required_name]:
            if alias in frame.columns:
                canonical[required_name] = alias
                break
        if required_name not in canonical:
            raise ValueError(f"Missing required transaction field: {required_name}")

    for canonical_name in ("description", "category"):
        for alias in COLUMN_ALIASES[canonical_name]:
            if alias in frame.columns:
                canonical[canonical_name] = alias
                break

    metadata = {
        "source": str(source.resolve()),
        "dataset_version": dataset_version,
        "required_fields": [
            "transaction_id",
            "product_id",
            "timestamp",
            "quantity",
            "price",
        ],
        "row_count": len(frame),
    }
    if "category" not in canonical:
        frame["Category"] = "Uncategorized"
        canonical["category"] = "Category"
    if "description" not in canonical:
        frame["Description"] = ""
        canonical["description"] = "Description"

    rename = {
        canonical["transaction_id"]: "transaction_id",
        canonical["product_id"]: "product_id",
        canonical["timestamp"]: "timestamp",
        canonical["quantity"]: "quantity",
        canonical["price"]: "price",
        canonical["description"]: "description",
        canonical["category"]: "category",
    }
    frame = frame.rename(columns=rename)
    return frame, metadata

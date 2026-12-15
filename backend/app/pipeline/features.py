from __future__ import annotations

from typing import Any

import pandas as pd

FEATURE_NAMES = [
    "recency_days",
    "purchase_frequency",
    "average_quantity",
    "average_price",
    "category_demand_velocity",
    "product_popularity",
]


def build_feature_dataset(
    transactions: pd.DataFrame,
    *,
    feature_cutoff: pd.Timestamp,
    sell_through_window_days: int = 30,
) -> pd.DataFrame:
    cutoff = pd.Timestamp(feature_cutoff)
    future_end = cutoff + pd.Timedelta(days=sell_through_window_days)
    historical = transactions.loc[
        transactions["timestamp"].le(cutoff)
    ].copy()
    future = transactions.loc[
        transactions["timestamp"].gt(cutoff)
        & transactions["timestamp"].le(future_end)
    ].copy()
    if historical.empty:
        return pd.DataFrame(columns=[*FEATURE_NAMES, "target", "snapshot_date", "product_id"])

    future_products = set(future["product_id"].dropna().astype(str))
    category_counts = historical.groupby("category", observed=True)["quantity"].count()
    historical_span = max(
        1.0,
        (cutoff - historical["timestamp"].min()).total_seconds() / 86400.0,
    )

    rows: list[dict[str, Any]] = []
    for product_id, product_transactions in historical.groupby("product_id"):
        last_purchase = product_transactions["timestamp"].max()
        category = str(product_transactions["category"].mode().iloc[0])
        rows.append(
            {
                "product_id": str(product_id),
                "snapshot_date": cutoff,
                "recency_days": (cutoff - last_purchase).total_seconds() / 86400.0,
                "purchase_frequency": len(product_transactions),
                "average_quantity": float(product_transactions["quantity"].mean()),
                "average_price": float(product_transactions["price"].mean()),
                "category_demand_velocity": (
                    float(category_counts.get(category, 0)) / historical_span
                ),
                "product_popularity": int(len(product_transactions)),
                "target": int(str(product_id) in future_products),
            }
        )
    return pd.DataFrame(rows).sort_values(["snapshot_date", "product_id"]).reset_index(drop=True)

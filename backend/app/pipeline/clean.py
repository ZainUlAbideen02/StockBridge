from __future__ import annotations

from dataclasses import asdict, dataclass

import pandas as pd


@dataclass(frozen=True)
class CleaningReport:
    before_rows: int
    after_rows: int
    cancelled_rows: int
    invalid_quantity_rows: int
    invalid_price_rows: int
    duplicate_rows: int
    missing_product_rows: int
    missing_category_filled: int
    nulls_after_cleaning: dict[str, int]

    def to_dict(self) -> dict:
        return asdict(self)


def clean_transactions(frame: pd.DataFrame) -> tuple[pd.DataFrame, CleaningReport]:
    before = len(frame)
    cleaned = frame.copy()

    cleaned["timestamp"] = pd.to_datetime(cleaned["timestamp"], errors="coerce")
    cleaned["quantity"] = pd.to_numeric(cleaned["quantity"], errors="coerce")
    cleaned["price"] = pd.to_numeric(cleaned["price"], errors="coerce")
    cleaned["product_id"] = cleaned["product_id"].astype("string").str.strip()
    cleaned["category"] = cleaned["category"].fillna("Uncategorized").astype("string").str.strip()
    missing_category = int(cleaned["category"].eq("").sum())
    cleaned["category"] = cleaned["category"].replace("", "Uncategorized")

    invoice = cleaned["transaction_id"].astype("string").str.strip()
    cancelled = invoice.str.upper().str.startswith("C", na=False)
    invalid_quantity = cleaned["quantity"].isna() | cleaned["quantity"].le(0)
    invalid_price = cleaned["price"].isna() | cleaned["price"].le(0)
    missing_product = cleaned["product_id"].isna() | cleaned["product_id"].eq("")
    invalid_timestamp = cleaned["timestamp"].isna()

    counts = {
        "cancelled_rows": int(cancelled.sum()),
        "invalid_quantity_rows": int(invalid_quantity.sum()),
        "invalid_price_rows": int(invalid_price.sum()),
        "missing_product_rows": int(missing_product.sum()),
    }
    cleaned = cleaned.loc[
        ~cancelled
        & ~invalid_quantity
        & ~invalid_price
        & ~missing_product
        & ~invalid_timestamp
    ].copy()
    duplicate_count = int(cleaned.duplicated(
        subset=["transaction_id", "product_id", "timestamp", "quantity", "price"],
        keep="first",
    ).sum())
    cleaned = cleaned.drop_duplicates(
        subset=["transaction_id", "product_id", "timestamp", "quantity", "price"],
        keep="first",
    )

    report = CleaningReport(
        before_rows=before,
        after_rows=len(cleaned),
        cancelled_rows=counts["cancelled_rows"],
        invalid_quantity_rows=counts["invalid_quantity_rows"],
        invalid_price_rows=counts["invalid_price_rows"],
        duplicate_rows=duplicate_count,
        missing_product_rows=counts["missing_product_rows"],
        missing_category_filled=missing_category,
        nulls_after_cleaning={
            str(column): int(cleaned[column].isna().sum())
            for column in cleaned.columns
        },
    )
    return cleaned.reset_index(drop=True), report

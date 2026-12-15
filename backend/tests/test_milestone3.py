from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.db.mongo_repositories import MongoRepositories
from app.db.mongodb import MongoDatabaseManager
from app.main import create_app
from app.pipeline.clean import clean_transactions
from app.pipeline.evaluate import evaluate_baseline, save_evaluation
from app.pipeline.features import FEATURE_NAMES, build_feature_dataset
from app.pipeline.gather import gather_transactions
from app.pipeline.model import predict_sell_through, train_baseline_model
from app.schemas.health import DependencyStatus

FIXTURE = Path(__file__).parent / "fixtures" / "online_retail_fixture.csv"


def test_gather_and_clean_rules() -> None:
    gathered, metadata = gather_transactions(FIXTURE, dataset_version="fixture-v1")
    assert metadata["dataset_version"] == "fixture-v1"
    assert len(gathered) == 8
    assert {"transaction_id", "product_id", "timestamp", "quantity", "price"}.issubset(gathered)

    cleaned, report = clean_transactions(gathered)
    assert report.cancelled_rows == 1
    assert report.invalid_quantity_rows == 1
    assert report.duplicate_rows == 1
    assert report.before_rows == 8
    assert report.after_rows == 5
    assert cleaned["quantity"].gt(0).all()
    assert cleaned["price"].gt(0).all()
    assert not cleaned["transaction_id"].astype(str).str.startswith("C").any()


def test_future_transactions_not_used_in_historical_features() -> None:
    gathered, _ = gather_transactions(FIXTURE)
    cleaned, _ = clean_transactions(gathered)
    cutoff = pd.Timestamp("2026-01-31")
    dataset = build_feature_dataset(
        cleaned,
        feature_cutoff=cutoff,
        sell_through_window_days=30,
    )
    a100 = dataset.loc[dataset["product_id"] == "A100"].iloc[0]
    assert a100["purchase_frequency"] == 1
    assert a100["target"] == 1


def test_feature_and_inference_columns_match(tmp_path: Path) -> None:
    gathered, _ = gather_transactions(FIXTURE)
    cleaned, _ = clean_transactions(gathered)
    dataset = pd.concat(
        [
            build_feature_dataset(
                cleaned,
                feature_cutoff=pd.Timestamp("2026-01-15"),
            ),
            build_feature_dataset(
                cleaned,
                feature_cutoff=pd.Timestamp("2026-01-31"),
            ),
        ],
        ignore_index=True,
    )
    pipeline, context = train_baseline_model(dataset, artifact_dir=tmp_path)
    evaluation = evaluate_baseline(pipeline, context["test"], context["feature_names"])
    evaluation_path = save_evaluation(evaluation, artifact_dir=tmp_path)
    assert evaluation_path.exists()
    assert {"accuracy", "precision", "recall", "f1", "confusion_matrix"} <= set(evaluation)

    inference = dataset[FEATURE_NAMES].head(1).copy()
    predictions = predict_sell_through(
        tmp_path / "sell_through_v1.joblib",
        inference,
    )
    assert len(predictions) == 1
    assert context["feature_names"] == FEATURE_NAMES
    assert list(inference.columns) == FEATURE_NAMES


class FakeCursor:
    def __init__(self, documents: list[dict[str, Any]]) -> None:
        self.documents = documents

    def __aiter__(self):
        async def iterator():
            for document in self.documents:
                yield document

        return iterator()


class FakeCollection:
    def __init__(self) -> None:
        self.documents: dict[str, dict[str, Any]] = {}

    async def insert_one(self, document: dict[str, Any]) -> Any:
        self.documents[document["id"]] = dict(document)
        return None

    async def find_one(self, query: dict[str, Any]) -> dict[str, Any] | None:
        for document in self.documents.values():
            if all(document.get(key) == value for key, value in query.items()):
                return dict(document)
        return None

    async def update_one(self, query: dict[str, Any], update: dict[str, Any]) -> Any:
        document = await self.find_one(query)
        if document is not None:
            document.update(update["$set"])
            self.documents[document["id"]] = document
        return None

    async def delete_one(self, query: dict[str, Any]) -> Any:
        document = await self.find_one(query)
        if document is not None:
            del self.documents[document["id"]]
            return type("DeleteResult", (), {"deleted_count": 1})()
        return type("DeleteResult", (), {"deleted_count": 0})()

    def find(self, _query: dict[str, Any]) -> FakeCursor:
        return FakeCursor([dict(document) for document in self.documents.values()])


class FakeMongoManager(MongoDatabaseManager):
    def __init__(self) -> None:
        super().__init__(uri="mongodb://fake:27017", db_name="stockbridge_test")
        self.collections = {
            "users": FakeCollection(),
            "shops": FakeCollection(),
            "inventory": FakeCollection(),
        }

    async def connect(self) -> DependencyStatus:
        return DependencyStatus(status="connected")

    async def ping(self) -> DependencyStatus:
        return DependencyStatus(status="connected")

    async def close(self) -> None:
        return None

    def get_collection(self, name: str):
        return self.collections[name]


def test_application_selects_mongo_repositories_and_persists_registration() -> None:
    settings = Settings(
        mongodb_uri="mongodb://fake:27017",
        mongodb_db_name="stockbridge_test",
        app_env="test",
        jwt_secret="test-only-persistence-secret-32bytes",
    )
    db_manager = FakeMongoManager()

    first_app = create_app(settings=settings, db_manager=db_manager)
    with TestClient(first_app) as client:
        registration = client.post(
            "/auth/register",
            json={
                "username": "persistedowner",
                "email": "persisted@example.com",
                "password": "StrongPass1",
            },
        )
        assert registration.status_code == 201
        assert first_app.state.persistence_mode == "mongodb"
        assert isinstance(first_app.state.repositories, MongoRepositories)

    second_app = create_app(settings=settings, db_manager=db_manager)
    with TestClient(second_app) as client:
        login = client.post(
            "/auth/token",
            data={"username": "persisted@example.com", "password": "StrongPass1"},
        )
        assert login.status_code == 200

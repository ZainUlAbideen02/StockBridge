from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import pandas as pd
import pytest
from fastapi.testclient import TestClient
from pymongo.errors import DuplicateKeyError

from app.core.config import Settings
from app.db.mongo_repositories import MongoRepositories
from app.db.mongodb import MongoDatabaseManager
from app.main import create_app
from app.pipeline.clean import clean_transactions
from app.pipeline.evaluate import evaluate_baseline, save_evaluation
from app.pipeline.features import FEATURE_NAMES, build_feature_dataset
from app.pipeline.gather import gather_transactions
from app.pipeline.model import predict_sell_through, train_baseline_model
from app.pipeline.run import run_pipeline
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
        for existing in self.documents.values():
            if "email" in document and existing.get("email") == document["email"]:
                raise DuplicateKeyError(
                    "duplicate",
                    details={"keyValue": {"email": document["email"]}},
                )
            if "username" in document and existing.get("username") == document["username"]:
                raise DuplicateKeyError(
                    "duplicate",
                    details={"keyValue": {"username": document["username"]}},
                )
            if (
                "owner_user_id" in document
                and existing.get("owner_user_id") == document["owner_user_id"]
            ):
                raise DuplicateKeyError(
                    "duplicate",
                    details={"keyValue": {"owner_user_id": document["owner_user_id"]}},
                )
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
            "offers": FakeCollection(),
            "payments": FakeCollection(),
            "deliveries": FakeCollection(),
            "predictions": FakeCollection(),
            "matches": FakeCollection(),
            "audit_logs": FakeCollection(),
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


def test_pipeline_cli_fixture_runs(tmp_path: Path) -> None:
    report = run_pipeline(
        str(FIXTURE),
        artifact_dir=str(tmp_path),
    )
    assert report["cleaning"]["before_rows"] == 8
    assert report["evaluation"]["test_rows"] >= 1
    assert (tmp_path / "sell_through_v1.joblib").exists()
    assert (tmp_path / "evaluation_v1.json").exists()


def test_pipeline_missing_source_fails_clearly(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="Transaction source not found"):
        run_pipeline(str(tmp_path / "missing.xlsx"), artifact_dir=str(tmp_path))


def test_prediction_missing_artifact_and_offer_workflow() -> None:
    settings = Settings(
        mongodb_uri=None,
        app_env="test",
        jwt_secret="test-only-completion-secret-32bytes",
    )
    app = create_app(settings=settings)
    with TestClient(app) as client:
        registration = client.post(
            "/auth/register",
            json={
                "username": "workflowowner",
                "email": "workflow@example.com",
                "password": "StrongPass1",
            },
        )
        assert registration.status_code == 201
        login = client.post(
            "/auth/token",
            data={"username": "workflowowner", "password": "StrongPass1"},
        )
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        prediction = client.post(
            "/predictions/sell-through",
            headers=headers,
            json={
                "recency_days": 10,
                "purchase_frequency": 5,
                "average_quantity": 10,
                "average_price": 25,
                "category_demand_velocity": 2,
                "product_popularity": 5,
            },
        )
        assert prediction.status_code in {503, 200}

        invalid = client.post(
            "/predictions/sell-through",
            headers=headers,
            json={
                "recency_days": -1,
                "purchase_frequency": 5,
                "average_quantity": 10,
                "average_price": 25,
                "category_demand_velocity": 2,
                "product_popularity": 5,
            },
        )
        assert invalid.status_code == 422

        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["persistence_mode"] == "in_memory"

        pending_offer = client.post(
            "/offers",
            headers=headers,
            json={
                "recipient_shop_id": "missing",
                "listing_id": "missing",
                "offer_type": "purchase",
                "cash_amount": 10,
                "is_simulated": True,
            },
        )
        assert pending_offer.status_code in {403, 404}


def test_mongo_repository_crud_and_duplicate_handling() -> None:
    db_manager = FakeMongoManager()
    repositories = MongoRepositories(db_manager)

    async def exercise():
        created = await repositories.users.create(
            {
                "id": "one",
                "username": "mongoowner",
                "email": "mongo@example.com",
                "password_hash": "hashed",
                "role": "user",
            }
        )
        assert (await repositories.users.get(created["id"])) is not None
        assert len(await repositories.users.list()) == 1
        updated = await repositories.users.update(created["id"], {"role": "admin"})
        assert updated["role"] == "admin"
        from app.db.mongo_repositories import RepositoryDuplicateError

        with pytest.raises(RepositoryDuplicateError, match="Duplicate email"):
            await repositories.users.create(
                {
                    "id": "two",
                    "username": "another",
                    "email": "mongo@example.com",
                    "password_hash": "hashed",
                    "role": "user",
                }
            )
        assert await repositories.users.delete(created["id"])
        assert await repositories.users.get(created["id"]) is None

    asyncio.run(exercise())


def test_match_ranking_and_metrics_output() -> None:
    settings = Settings(
        mongodb_uri=None,
        app_env="test",
        jwt_secret="test-only-matching-secret-32bytes",
    )
    app = create_app(settings=settings)
    with TestClient(app) as client:
        registration = client.post(
            "/auth/register",
            json={
                "username": "matchingowner",
                "email": "matching@example.com",
                "password": "StrongPass1",
            },
        )
        user = registration.json()
        login = client.post(
            "/auth/token",
            data={"username": "matchingowner", "password": "StrongPass1"},
        )
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        async def seed():
            shop = await app.state.repositories.shops.create(
                {
                    "owner_user_id": user["id"],
                    "shop_name": "Test Grocery",
                    "owner_contact": "test@example.com",
                    "location": "Lahore",
                    "business_category": "Grocery",
                    "verification_status": "approved",
                    "is_simulated": True,
                }
            )
            listing = await app.state.repositories.inventory.create(
                {
                    "shop_id": shop["id"],
                    "category": "Grocery",
                    "product_name": "Rice",
                    "description": "Fixture listing",
                    "quantity": 10,
                    "condition": "new",
                    "unit_cost": 8,
                    "asking_price": 10,
                    "location": "Lahore",
                    "inventory_age_days": 20,
                    "target_sell_through_days": 30,
                    "listing_status": "active",
                    "is_simulated": True,
                }
            )
            return listing

        listing = asyncio.run(seed())

        match = client.post(
            "/matches/rank",
            headers=headers,
            json={
                "listing_id": listing["id"],
                "limit": 10,
                "is_simulated": True,
            },
        )
        assert match.status_code == 200
        assert isinstance(match.json()["matches"], list)

        metrics = client.get("/metrics", headers=headers)
        assert metrics.status_code == 200
        assert "inventory" in metrics.json()
        assert "model" in metrics.json()

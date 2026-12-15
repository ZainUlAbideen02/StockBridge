import json
from pathlib import Path

import pandas as pd
from fastapi import APIRouter, Depends, Request

from app.auth.dependencies import get_current_user
from app.core.exceptions import StockBridgeHTTPException, not_found
from app.pipeline.features import FEATURE_NAMES
from app.repositories import utc_now
from app.schemas.serving import (
    MatchRequest,
    MatchResponse,
    MatchResult,
    MetricsResponse,
    PredictionRequest,
    PredictionResponse,
)

router = APIRouter(tags=["model-serving"])
predictions_router = APIRouter(prefix="/predictions", tags=["predictions"])
matches_router = APIRouter(prefix="/matches", tags=["matches"])
metrics_router = APIRouter(prefix="/metrics", tags=["metrics"])


def load_model_artifact(app: object) -> dict | None:
    cached = getattr(app.state, "model_artifact", None)
    artifact_dir = getattr(app.state, "model_artifact_dir", Path("artifacts/sell_through"))
    evaluation_path = Path(artifact_dir) / "evaluation_v1.json"
    if cached is not None:
        if "evaluation" not in cached and evaluation_path.exists():
            cached["evaluation"] = json.loads(evaluation_path.read_text(encoding="utf-8"))
        return cached
    model_path = Path(artifact_dir) / "sell_through_v1.joblib"
    evaluation_path = Path(artifact_dir) / "evaluation_v1.json"
    if not model_path.exists():
        return None
    import joblib

    artifact = joblib.load(model_path)
    model_payload = dict(artifact)
    if evaluation_path.exists():
        model_payload["evaluation"] = json.loads(evaluation_path.read_text(encoding="utf-8"))
    app.state.model_artifact = model_payload
    app.state.model_artifact_path = model_path
    return model_payload


@predictions_router.post("/sell-through", response_model=PredictionResponse)
async def predict(
    payload: PredictionRequest,
    request: Request,
    current_user: dict = Depends(get_current_user),
) -> PredictionResponse:
    artifact = load_model_artifact(request.app)
    if artifact is None:
        raise StockBridgeHTTPException(
            503,
            "Sell-through model artifacts are unavailable. Train the pipeline first.",
        )

    frame = pd.DataFrame(
        [{name: getattr(payload, name) for name in FEATURE_NAMES}]
    )
    pipeline = artifact["pipeline"]
    probabilities = pipeline.predict_proba(frame[FEATURE_NAMES])[0]
    prediction = int(pipeline.predict(frame[FEATURE_NAMES])[0])
    probability = float(probabilities[prediction])
    now = utc_now()
    await request.app.state.repositories.predictions.create(
        {
            "user_id": current_user["id"],
            "input": payload.model_dump(),
            "output": {"prediction": prediction, "probability": probability},
            "model_version": "v1",
            "is_simulated": payload.is_simulated,
            "created_at": now,
            "timestamp": now,
        }
    )
    return PredictionResponse(
        prediction=prediction,
        probability=probability,
        model_version="v1",
        is_simulated=payload.is_simulated,
        source_metadata=artifact.get("source_metadata"),
        training_metadata={
            "train_snapshot_cutoff": artifact.get("train_snapshot_cutoff"),
            "test_snapshot_dates": artifact.get("test_snapshot_dates"),
            "feature_names": artifact.get("feature_names"),
        },
    )


@matches_router.post("/rank", response_model=MatchResponse)
async def rank_matches(
    payload: MatchRequest,
    request: Request,
    current_user: dict = Depends(get_current_user),
) -> MatchResponse:
    listing = await request.app.state.repositories.inventory.get(payload.listing_id)
    if listing is None:
        raise not_found("Inventory listing")

    shops = await request.app.state.repositories.shops.list()
    inventory = await request.app.state.repositories.inventory.list()
    matches: list[MatchResult] = []
    for shop in shops:
        if shop["verification_status"] != "approved":
            continue
        shop_listings = [
            item
            for item in inventory
            if item["shop_id"] == shop["id"]
            and item["id"] != payload.listing_id
            and item["listing_status"] == "active"
        ]
        if not shop_listings:
            continue

        category_match = max(
            (
                1.0 if item["category"].lower() == listing["category"].lower() else 0.0
                for item in shop_listings
            ),
            default=0.0,
        )
        location_fit = max(
            (
                1.0 if item["location"].lower() == listing["location"].lower() else 0.0
                for item in shop_listings
            ),
            default=0.0,
        )
        demand_signal = max(
            (1.0 / (1.0 + abs(float(item["asking_price"]) - float(listing["asking_price"])))
             for item in shop_listings),
            default=0.0,
        )
        price_compatibility = max(
            (
                min(1.0, float(listing["asking_price"]) / max(float(item["asking_price"]), 0.01))
                if float(item["asking_price"]) > 0
                else 0.0
                for item in shop_listings
            ),
            default=0.0,
        )
        score = (
            0.35 * category_match
            + 0.25 * location_fit
            + 0.25 * demand_signal
            + 0.15 * price_compatibility
        )
        matches.append(
            MatchResult(
                shop_id=shop["id"],
                shop_name=shop["shop_name"],
                listing_id=max(
                    shop_listings,
                    key=lambda item: (
                        item["category"].lower() == listing["category"].lower(),
                        item["location"].lower() == listing["location"].lower(),
                    ),
                )["id"],
                score=round(score, 4),
                explanation={
                    "category_similarity": category_match,
                    "demand_signal": demand_signal,
                    "location_fit": location_fit,
                    "price_compatibility": price_compatibility,
                },
            )
        )

    matches.sort(key=lambda item: item.score, reverse=True)
    matches = matches[: payload.limit]
    now = utc_now()
    await request.app.state.repositories.matches.create(
        {
            "user_id": current_user["id"],
            "input": payload.model_dump(),
            "output": [match.model_dump() for match in matches],
            "model_version": "rule-v1",
            "is_simulated": payload.is_simulated,
            "created_at": now,
            "timestamp": now,
        }
    )
    return MatchResponse(
        listing_id=payload.listing_id,
        matches=matches,
        is_simulated=payload.is_simulated,
    )


@metrics_router.get("", response_model=MetricsResponse)
async def metrics(
    request: Request,
    current_user: dict = Depends(get_current_user),
) -> MetricsResponse:
    model_artifact = load_model_artifact(request.app)
    model_metrics = model_artifact.get("evaluation") if model_artifact else None
    inventory = await request.app.state.repositories.inventory.list()
    offers = await request.app.state.repositories.offers.list()
    payments = await request.app.state.repositories.payments.list()
    deliveries = await request.app.state.repositories.deliveries.list()
    predictions = await request.app.state.repositories.predictions.list()
    matches = await request.app.state.repositories.matches.list()

    return MetricsResponse(
        model=model_metrics,
        inventory={
            "total": len(inventory),
            "active": sum(item["listing_status"] == "active" for item in inventory),
            "simulated": sum(bool(item.get("is_simulated")) for item in inventory),
        },
        offers={
            "total": len(offers),
            "pending": sum(item["status"] == "pending" for item in offers),
            "accepted": sum(item["status"] == "accepted" for item in offers),
        },
        payments={
            "total": len(payments),
            "pending": sum(item["status"] == "pending" for item in payments),
        },
        deliveries={
            "total": len(deliveries),
            "pending": sum(item["status"] == "pending" for item in deliveries),
        },
        predictions=len(predictions),
        matches=len(matches),
    )

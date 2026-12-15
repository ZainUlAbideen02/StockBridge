import asyncio

import jwt
import pytest
from fastapi.testclient import TestClient

from app.auth.service import hash_password, verify_password
from app.core.config import Settings
from app.main import create_app
from app.repositories import InMemoryRepositories
from app.schemas.auth import UserRegister


@pytest.fixture
def repositories() -> InMemoryRepositories:
    return InMemoryRepositories()


@pytest.fixture
def client(repositories: InMemoryRepositories) -> TestClient:
    settings = Settings(
        mongodb_uri=None,
        app_env="test",
        jwt_secret="test-only-secret-key-for-stockbridge",
        jwt_access_token_expire_minutes=30,
    )
    app = create_app(settings=settings, repositories=repositories)
    with TestClient(app) as test_client:
        yield test_client


def register(
    client: TestClient,
    username: str = "shopowner",
    email: str = "owner@example.com",
) -> dict:
    response = client.post(
        "/auth/register",
        json={"username": username, "email": email, "password": "StrongPass1"},
    )
    assert response.status_code == 201
    return response.json()


def login(client: TestClient, username: str = "shopowner", password: str = "StrongPass1") -> str:
    response = client.post(
        "/auth/token",
        data={"username": username, "password": password},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_registration_password_validation() -> None:
    with pytest.raises(ValueError):
        UserRegister(username="bad name", email="owner@example.com", password="StrongPass1")
    with pytest.raises(ValueError):
        UserRegister(username="valid", email="owner@example.com", password="weak")


def test_password_hashing_is_salted_and_verifies() -> None:
    first = hash_password("StrongPass1")
    second = hash_password("StrongPass1")
    assert first != second
    assert first != "StrongPass1"
    assert verify_password("StrongPass1", first)
    assert not verify_password("WrongPass1", first)


def test_register_login_me_and_token_role(
    client: TestClient,
    repositories: InMemoryRepositories,
) -> None:
    user = register(client)
    assert "password" not in user
    assert "password_hash" not in user

    token = login(client)
    me = client.get("/auth/me", headers=auth_headers(token))
    assert me.status_code == 200
    assert me.json()["id"] == user["id"]

    stored = asyncio.run(repositories.users.get(user["id"]))
    assert stored is not None
    assert stored["password_hash"].startswith("$argon2")


def test_missing_invalid_and_expired_tokens_return_401(client: TestClient) -> None:
    assert client.get("/auth/me").status_code == 401
    assert client.get("/auth/me", headers={"Authorization": "Bearer invalid"}).status_code == 401
    expired = jwt.encode(
        {"sub": "missing-user", "role": "user", "exp": 0},
        "test-only-secret-key-for-stockbridge",
        algorithm="HS256",
    )
    assert client.get("/auth/me", headers=auth_headers(expired)).status_code == 401


def test_non_admin_is_forbidden_from_admin_shop_route(client: TestClient) -> None:
    register(client)
    token = login(client)
    response = client.get("/shops/admin", headers=auth_headers(token))
    assert response.status_code == 403


def test_shop_approval_flow(
    client: TestClient,
    repositories: InMemoryRepositories,
) -> None:
    owner = register(client)
    owner_token = login(client)
    shop_response = client.post(
        "/shops",
        headers=auth_headers(owner_token),
        json={
            "shop_name": "North Market",
            "owner_contact": "owner@example.com",
            "location": "Lahore",
            "business_category": "Grocery",
            "is_simulated": True,
        },
    )
    assert shop_response.status_code == 201
    shop = shop_response.json()
    assert shop["owner_user_id"] == owner["id"]
    assert shop["verification_status"] == "pending"

    asyncio.run(repositories.users.create(
        {
            "username": "admin",
            "email": "admin@example.com",
            "password_hash": hash_password("AdminPass1"),
            "role": "admin",
            "is_active": True,
            "created_at": shop["created_at"],
            "updated_at": shop["created_at"],
        }
    ))
    admin_token = client.post(
        "/auth/token",
        data={"username": "admin", "password": "AdminPass1"},
    ).json()["access_token"]

    admin_list = client.get("/shops/admin", headers=auth_headers(admin_token))
    assert admin_list.status_code == 200
    assert len(admin_list.json()) == 1

    approved = client.patch(
        f"/shops/admin/{shop['id']}/approve",
        headers=auth_headers(admin_token),
    )
    assert approved.status_code == 200
    assert approved.json()["verification_status"] == "approved"


def test_pending_shop_cannot_create_inventory(client: TestClient) -> None:
    register(client)
    token = login(client)
    client.post(
        "/shops",
        headers=auth_headers(token),
        json={
            "shop_name": "North Market",
            "owner_contact": "owner@example.com",
            "location": "Lahore",
            "business_category": "Grocery",
        },
    )
    response = client.post(
        "/inventory",
        headers=auth_headers(token),
        json={
            "category": "Grocery",
            "product_name": "Rice",
            "description": "Surplus bags",
            "quantity": 10,
            "condition": "new",
            "unit_cost": 8.0,
            "asking_price": 10.0,
            "location": "Lahore",
            "inventory_age_days": 20,
            "target_sell_through_days": 30,
            "listing_status": "active",
            "is_simulated": True,
        },
    )
    assert response.status_code == 403


def test_inventory_crud_validation_and_ownership(
    client: TestClient,
    repositories: InMemoryRepositories,
) -> None:
    register(client)
    owner_token = login(client)
    shop = client.post(
        "/shops",
        headers=auth_headers(owner_token),
        json={
            "shop_name": "North Market",
            "owner_contact": "owner@example.com",
            "location": "Lahore",
            "business_category": "Grocery",
        },
    ).json()
    asyncio.run(
        repositories.shops.update(shop["id"], {"verification_status": "approved"})
    )

    create = client.post(
        "/inventory",
        headers=auth_headers(owner_token),
        json={
            "category": "Grocery",
            "product_name": "Rice",
            "description": "Surplus bags",
            "quantity": 10,
            "condition": "new",
            "unit_cost": 8.0,
            "asking_price": 10.0,
            "location": "Lahore",
            "inventory_age_days": 20,
            "target_sell_through_days": 30,
            "listing_status": "active",
            "is_simulated": True,
        },
    )
    assert create.status_code == 201
    listing = create.json()
    assert listing["shop_id"] == shop["id"]

    invalid = client.post(
        "/inventory",
        headers=auth_headers(owner_token),
        json={
            "category": "Grocery",
            "product_name": "Rice",
            "quantity": 0,
            "condition": "new",
            "unit_cost": 8.0,
            "asking_price": 10.0,
            "location": "Lahore",
            "inventory_age_days": 20,
            "target_sell_through_days": 30,
        },
    )
    assert invalid.status_code == 422

    update = client.put(
        f"/inventory/{listing['id']}",
        headers=auth_headers(owner_token),
        json={"quantity": 12, "asking_price": 9.5},
    )
    assert update.status_code == 200
    assert update.json()["quantity"] == 12

    register(client, "otherowner", "other@example.com")
    second_token = login(client, "otherowner")
    forbidden = client.put(
        f"/inventory/{listing['id']}",
        headers=auth_headers(second_token),
        json={"quantity": 99},
    )
    assert forbidden.status_code == 403

    delete = client.delete(f"/inventory/{listing['id']}", headers=auth_headers(owner_token))
    assert delete.status_code == 204


def test_inventory_filter_query(
    client: TestClient,
    repositories: InMemoryRepositories,
) -> None:
    register(client)
    token = login(client)
    shop = client.post(
        "/shops",
        headers=auth_headers(token),
        json={
            "shop_name": "North Market",
            "owner_contact": "owner@example.com",
            "location": "Lahore",
            "business_category": "Grocery",
        },
    ).json()
    asyncio.run(
        repositories.shops.update(shop["id"], {"verification_status": "approved"})
    )
    client.post(
        "/inventory",
        headers=auth_headers(token),
        json={
            "category": "Electronics",
            "product_name": "Scanner",
            "quantity": 3,
            "condition": "used",
            "unit_cost": 20,
            "asking_price": 25,
            "location": "Karachi",
            "inventory_age_days": 30,
            "target_sell_through_days": 45,
            "listing_status": "active",
        },
    )
    response = client.get(
        "/inventory?category=Electronics&location=Karachi&min_price=20&max_price=30",
        headers=auth_headers(token),
    )
    assert response.status_code == 200
    assert len(response.json()) == 1

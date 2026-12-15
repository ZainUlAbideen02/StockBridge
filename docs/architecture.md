# StockBridge Architecture

## 1. Current Milestone 1 Boundary

In Milestone 1, StockBridge establishes a clean separation between the static-capable web client and the API service:

```
┌──────────────────────────────┐        HTTP/JSON (future)        ┌──────────────────────────────┐
│  frontend/ (Next.js App      │ ───────────────────────────────▶ │  backend/ (FastAPI)          │
│  Router, TypeScript)         │                                  │  - GET /health               │
│  - Static public landing     │                                  │  - Pydantic settings/schemas │
│  - Reusable UI components    │                                  │  - MongoDatabaseManager      │
│  - Typed fetchApi() helper   │                                  └──────────────┬───────────────┘
└──────────────────────────────┘                                                 │
                                                                                 ▼ (optional in v1)
                                                                  ┌──────────────────────────────┐
                                                                  │  MongoDB                     │
                                                                  │  (non-blocking on startup)   │
                                                                  └──────────────────────────────┘
```

- **Frontend (`frontend/`)**: Next.js App Router with TypeScript. The public landing page (`src/app/page.tsx`) is statically generated (`force-static`). Future client/server API calls will use `src/lib/api.ts` and `AsyncStateNotice` conventions.
- **Backend (`backend/`)**: FastAPI application (`app/main.py`) with environment-driven configuration (`app/core/config.py`) and an async MongoDB manager (`app/db/mongodb.py`). The server starts even if `MONGODB_URI` is unset or MongoDB is unreachable, reporting dependency state via `GET /health`.

---

## 2. Data Labeling & Simulation Policy

StockBridge v1 is a semester project prototype:
- **Public Transaction Data**: Historical public retail/transaction datasets will be used in the offline ML pipeline.
- **Simulated Marketplace Records**: All shop profiles, inventory listings, offers, simulated payment statuses, and delivery coordination records created or seeded in the application will be **clearly labeled as simulated** (e.g., `is_simulated: true` / UI badges).
- **No Real Money or Couriers**: StockBridge does **not** process real financial transactions, integrate with payment gateways, or dispatch real courier shipments.

---

## 3. Implemented Milestone 2 Modules

- **Authentication**: Argon2 password hashing, OAuth2 password login, short-lived JWT access tokens, `get_current_user`, and `require_admin` dependencies.
- **Users**: In-memory or Mongo-ready repository boundaries, public `user` and `admin` roles, active-user checks, and passwords that are never returned.
- **Shops**: One shop profile per owner, `pending`/`approved`/`rejected`/`suspended` lifecycle, and administrator approval routes.
- **Inventory**: Category-neutral validated listings with owner/admin management and filters for category, location, status, and price range.
- **MongoDB**: `MongoDatabaseManager` remains optional. Startup does not fail when `MONGODB_URI` is unset. Tests use isolated in-memory repositories and never require a live MongoDB server.

No payment, courier, or ML prediction behavior is implemented. Payment, delivery, inventory, public transaction, and shop data may be simulated.

## 3.1 Repository Selection Strategy

- Explicit `repositories` passed to `create_app()` are test overrides.
- Without `MONGODB_URI`, the application uses `InMemoryRepositories` in an explicit local/test mode.
- With a configured URI and a successful startup ping, the application constructs `MongoRepositories` for users, shops, and inventory.
- With a configured URI but failed connectivity, `/health` reports degraded/unavailable and `persistence_mode` is `in_memory_mongodb_unavailable`.
- MongoDB collections use unique indexes for user email and username, unique shop owner, shop status, inventory shop id, category, location, and listing status.
- Both in-memory and Mongo implementations expose the same async `create`, `get`, `list`, `update`, `delete`, and specialized lookup boundaries.
- Configured MongoDB does not silently fall back to memory after a successful connection.
- Mongo-unavailable startup uses `in_memory_mongodb_unavailable` and `/health` exposes that mode explicitly.

## 4. Shop Approval Lifecycle

1. A registered user creates a shop profile.
2. The shop starts in `pending`.
3. An administrator approves, rejects, or suspends the shop.
4. Only `approved` shops may create inventory listings or participate in offers later.
5. Rejected or suspended shops cannot create listings until an administrator restores approved status.

## 5. API Surface

| Area | Implemented Routes |
| --- | --- |
| Authentication | `POST /auth/register`, `POST /auth/token`, `GET /auth/me` |
| Shops | `POST /shops`, `GET /shops/me`, `PUT /shops/me` |
| Admin Shops | `GET /admin/shops`, `GET /shops/admin`, `PATCH /admin/shops/{id}/{approve,reject,suspend}`, `PATCH /shops/admin/{id}/{approve,reject,suspend}` |
| Inventory | `POST /inventory`, `GET /inventory`, `GET /inventory/{id}`, `PUT /inventory/{id}`, `DELETE /inventory/{id}` |
| Model serving | `POST /predictions/sell-through`, `POST /matches/rank`, `GET /metrics` |
| Offers | `POST /offers`, `GET /offers`, `PATCH /offers/{id}`, `PATCH /offers/{id}/dispute` |
| Simulated workflows | `GET /payments`, `PATCH /payments/{id}`, `GET /delivery`, `PATCH /delivery/{id}` |
| Admin review | `GET /admin/offers`, `GET /admin/inventory`, `GET /admin/audit` |

## 6. Planned StockBridge Modules

1. **Authentication & Role Management (`users`)**: Shop user and administrator roles with JWT/session-based access control.
2. **Shop Onboarding & Admin Verification (`shops`)**: Shops register with business metadata and remain restricted until an admin approves them to list inventory or trade.
3. **Surplus Inventory Catalog (`inventory`)**: Category-agnostic listings using common fields (category, condition, quantity, unit cost, asking value, target sell-through window).
4. **Offers & Exchange Engine (`offers`)**: Supports cash sales, inventory swaps, and mixed offers, plus exchange completion tracking.
5. **Simulated Payments & Delivery (`payments`, `deliveries`)**: State-machine tracking for simulated payment statuses and delivery coordination milestones.
6. **Admin & Marketplace Metrics (`audit_logs`)**: Approval queues, moderation actions, and marketplace health metrics.

---

## 7. First Sell-Through ML Pipeline

The public UCI Online Retail II dataset is the transaction-data source:
https://archive.ics.uci.edu/dataset/502/online+retail+ii

The dataset is downloaded or copied locally and is never committed to the repository.
Set `RETAIL_DATA_PATH` to a CSV or Excel file, or pass the path to `gather_transactions()`.
The pipeline records the source path and `RETAIL_DATASET_VERSION` in metadata.

The five modules are `gather.py`, `clean.py`, `features.py`, `model.py`, and `evaluate.py`.

Cleaning rules:

- Normalize timestamps, product identifiers, quantities, prices, and categories.
- Flag and remove invoices starting with `C` as cancellations.
- Remove non-positive or non-numeric quantities and prices.
- Remove missing product identifiers and timestamps.
- Remove exact duplicate transaction rows.
- Fill missing categories with `Uncategorized`.
- Report before/after counts, removed categories, and remaining null counts.

Target definition:

- Choose a historical feature cutoff.
- A product has target `1` if it appears in at least one valid transaction during the selected
  30-day window after the cutoff; otherwise target `0`.
- Future-window transactions are never used in historical feature calculations.

Stable feature columns:

1. `recency_days`
2. `purchase_frequency`
3. `average_quantity`
4. `average_price`
5. `category_demand_velocity`
6. `product_popularity`

Transformers are fit only on training rows. The baseline Logistic Regression model uses a
chronological 80/20 train/test split, and inference rejects feature lists whose names or order
differ from `FEATURE_NAMES`.

Artifacts are written under `artifacts/sell_through/` and are gitignored:

- `sell_through_v1.joblib`: baseline pipeline and stable feature names
- `evaluation_v1.json`: real accuracy, precision, recall, F1, confusion matrix, and test-row count

Public transaction data is used only for this offline pipeline. It is distinct from simulated
shop, inventory, offer, payment, and delivery records in the application. Buyer matching is not
implemented in this milestone.

The verified real-data run used the official UCI XLSX locally and produced real metrics:
accuracy 0.8621295279912184, precision 0.8481187435277874, recall 0.9289224952741021,
F1 0.8866835077589318, and confusion matrix `[[1470, 440], [188, 2457]]`. The SHA-256
of the source XLSX is recorded in `backend/data/README.md`.

---

## 8. Expected Future API Areas

| Area | Prefix (Planned) | Responsibility |
| --- | --- | --- |
| System | `/health` | Service and MongoDB dependency health (implemented in Milestone 1) |
| Authentication | `/auth` | Registration, login, token refresh, current user profile |
| Shops | `/shops` | Shop profile creation, status checks, directory |
| Inventory | `/inventory` | Create, search, filter, and manage surplus listings |
| Predictions | `/predictions` | AI sell-through likelihood for a selected time window |
| Matches | `/matches` | AI-ranked buyer-shop recommendations for listings |
| Offers | `/offers` | Cash, swap, and mixed offer creation, counteroffers, acceptance |
| Payments | `/payments` | Simulated payment status transitions |
| Delivery | `/delivery` | Simulated delivery coordination and handoff confirmation |
| Metrics | `/metrics` | Aggregated marketplace and exchange completion metrics |
| Admin | `/admin` | Shop approval/rejection, moderation, and audit visibility |

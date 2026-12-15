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

## 3. Planned StockBridge Modules

1. **Authentication & Role Management (`users`)**: Shop user and administrator roles with JWT/session-based access control.
2. **Shop Onboarding & Admin Verification (`shops`)**: Shops register with business metadata and remain restricted until an admin approves them to list inventory or trade.
3. **Surplus Inventory Catalog (`inventory`)**: Category-agnostic listings using common fields (category, condition, quantity, unit cost, asking value, target sell-through window).
4. **Offers & Exchange Engine (`offers`)**: Supports cash sales, inventory swaps, and mixed offers, plus exchange completion tracking.
5. **Simulated Payments & Delivery (`payments`, `deliveries`)**: State-machine tracking for simulated payment statuses and delivery coordination milestones.
6. **Admin & Marketplace Metrics (`audit_logs`)**: Approval queues, moderation actions, and marketplace health metrics.

---

## 4. Planned 5-Stage ML Pipeline

AI sell-through prediction (within a selected time window) and AI buyer-shop matching are **not yet implemented** in Milestone 1. They will be built in five separate stages:

1. **Data Gathering**: Ingest public retail transaction datasets alongside labeled simulated marketplace records.
2. **Data Cleaning**: Normalize categories, handle missing values, remove invalid quantities/prices, and standardize timestamps.
3. **Feature Engineering**: Derive sell-through window features, price-to-cost ratios, category demand velocity, and shop-level affinity signals.
4. **Model Training**: Train and serialize sell-through classification/regression and buyer-shop matching models.
5. **Evaluation**: Validate model behavior on held-out splits before exposing predictions through the FastAPI service.

---

## 5. Expected Future API Areas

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

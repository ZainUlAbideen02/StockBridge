# StockBridge

**StockBridge** is a B2B surplus inventory marketplace for independent retail shops across all categories. Shops can list slow-moving stock before it becomes dead stock, choose between cash sales, inventory swaps, or mixed offers, and coordinate fulfillment—supported by admin shop verification and upcoming AI sell-through prediction and buyer-shop matching.

> **Prototype Notice:** StockBridge v1 uses clearly labeled simulated shop, inventory, offer, payment, and delivery records alongside public transaction data. No real money processing or real courier integrations are implemented.

## Repository Structure

```text
.
├── backend/          # FastAPI service, Pydantic schemas, MongoDB abstraction, pytest suite
├── frontend/         # Next.js App Router (TypeScript) landing page & API conventions
├── docs/             # Architecture and planned module documentation
└── README.md
```

## Prerequisites

- **Node.js** 20+ and **npm**
- **Python** 3.11+ (Windows users: `py` or `python3`; `uv` also supported)
- **MongoDB** (optional for Milestone 1—the backend starts even when MongoDB is unavailable)

---

## Backend Setup (`backend/`)

1. Navigate to `backend/` and create a virtual environment:

   ```powershell
   cd backend
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   *(On macOS/Linux: `python3 -m venv .venv && source .venv/bin/activate`)*

2. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

3. Create your local `.env` file from the template:

   ```powershell
   Copy-Item .env.example .env
   ```

   Leave `MONGODB_URI=` empty to use explicit in-memory repositories for local/testing.
   Set it to a local or Atlas connection string for durable MongoDB persistence. If
   that connection fails, `/health` reports degraded/unavailable and the application
   runs in an explicitly labeled in-memory fallback mode rather than claiming durable storage.
   Set `JWT_SECRET` to a strong environment-only secret. `JWT_ACCESS_TOKEN_EXPIRE_MINUTES`
   defaults to 30 minutes.

4. Start the FastAPI server:

   ```powershell
   uvicorn app.main:app --reload --port 8000
   ```

5. Verify the health endpoint:

   - Open `http://localhost:8000/health` (or `http://localhost:8000/docs` for Swagger UI).
   - When MongoDB is not configured or unreachable, `/health` returns `200 OK` with `"status": "degraded"` and a clear `"database"` status.

6. Run backend tests and linter:

   ```powershell
   pytest -v
   ruff check .
   ```

---

## Milestone 2 API Summary

- `POST /auth/register` registers a shop user with a validated username, email, and strong password.
- `POST /auth/token` uses OAuth2 password form fields (`username`, `password`) and returns a short-lived JWT.
- `GET /auth/me` returns the authenticated user.
- `POST /shops`, `GET /shops/me`, and `PUT /shops/me` manage the current user's shop profile.
- `GET /admin/shops` and `/shops/admin` list shops for administrators.
- `PATCH /admin/shops/{id}/approve`, `/reject`, and `/suspend` (also available under `/shops/admin/{id}/...`) update the shop verification lifecycle.
- `POST /inventory`, `GET /inventory`, `GET /inventory/{id}`, `PUT /inventory/{id}`, and `DELETE /inventory/{id}` provide authenticated inventory CRUD.

Shop users start with the `user` role. Administrators use the `admin` role. Only approved shops may create listings; shop owners manage their own listings and administrators may manage every listing. Inventory supports category, location, listing status, and asking-price filters.

Environment variables:

```text
MONGODB_URI=
MONGODB_DB_NAME=stockbridge
JWT_SECRET=<required for authentication>
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30
CORS_ORIGINS=http://localhost:3000
RETAIL_DATA_PATH=
RETAIL_DATASET_VERSION=uci-online-retail-ii
RETAIL_DATA_PATH=/absolute/local/path/to/online_retail_II.xlsx
RETAIL_DATASET_VERSION=uci-online-retail-ii
```

Shop, inventory, public marketplace, payment, and delivery records may be simulated. Milestone 2 does not add real payment processing or courier integrations.

---

## First Sell-Through Pipeline

The pipeline in `backend/app/pipeline/` uses a local public UCI Online Retail II CSV or Excel file.
Download the dataset separately from the UCI Machine Learning Repository:
https://archive.ics.uci.edu/dataset/502/online+retail+ii
Set `RETAIL_DATA_PATH` or pass the local path to `gather_transactions()`. The repository does
not download or commit the large dataset.

Install and run the pipeline dependencies:

```powershell
cd backend
py -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q
```

The pipeline gathers a local source, cleans and de-duplicates valid transactions, computes
historical-only features, trains a baseline Logistic Regression classifier, and writes real
computed evaluation metrics plus model artifacts under `artifacts/sell_through/` (gitignored).

Additional protected API areas:

- `POST /predictions/sell-through`
- `POST /matches/rank`
- `GET /metrics`
- `POST /offers`, `GET /offers`, `PATCH /offers/{id}`, `PATCH /offers/{id}/dispute`
- `GET /payments`, `PATCH /payments/{id}`
- `GET /delivery`, `PATCH /delivery/{id}`
- `GET /admin/offers`, `GET /admin/inventory`, `GET /admin/audit`

Train on a local real or fixture source:

```powershell
cd backend
python -m app.pipeline.run --source C:\path\to\online_retail_II.xlsx --artifact-dir artifacts\sell_through
python -m app.pipeline.run --source tests\fixtures\online_retail_fixture.csv --artifact-dir artifacts\sell_through
```

Official real-data browser download:

1. Open https://archive.ics.uci.edu/dataset/502/online%2Bretail%2Bii
2. Use the official 43.5 MB Download link. It downloads `online_retail_II.zip`.
3. Extract `online_retail_II.xlsx` to `backend/data/raw/online_retail_II.xlsx`.
4. The dataset is licensed CC BY 4.0 and is gitignored. Provenance and SHA-256 are tracked in
   `backend/data/README.md`.

Real-data command from `backend/`:

```powershell
python -m app.pipeline.run --source data\raw\online_retail_II.xlsx --artifact-dir artifacts\sell_through
```

Verified real-data run metrics:

- Accuracy: `0.8621295279912184`
- Precision: `0.8481187435277874`
- Recall: `0.9289224952741021`
- F1: `0.8866835077589318`
- Confusion matrix: `[[1470, 440], [188, 2457]]`

---

## Demo Walkthrough

1. Start MongoDB, set `MONGODB_URI` and `JWT_SECRET`, then start FastAPI.
2. Start the Next.js frontend and open `/register`.
3. Register a shop user, create a shop profile, and have an administrator approve it.
4. Create active inventory listings from `/inventory`.
5. Train the sell-through pipeline on a local UCI file, then request a prediction.
6. Rank buyer shops and create purchase, swap, or mixed offers.
7. Accept an offer to create simulated payment and delivery records.
8. View status timelines and live backend metrics.

All offer, payment, delivery, marketplace, and demonstration records are clearly simulated.
They do not move money or trigger courier activity.

## Frontend Setup (`frontend/`)

1. Navigate to `frontend/` and install dependencies:

   ```powershell
   cd frontend
   npm install
   ```

2. Create your local environment file from the template:

   ```powershell
   Copy-Item .env.example .env.local
   ```

3. Start the development server:

   ```powershell
   npm run dev
   ```

   Open `http://localhost:3000` to view the StockBridge landing page.

4. Run lint and production build verification:

   ```powershell
   npm run lint
   npm run build
   ```

---

## Documentation

- [Architecture & Planned Modules](docs/architecture.md)

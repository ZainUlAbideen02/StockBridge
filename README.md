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

   Leave `MONGODB_URI=` empty to run without MongoDB, or set it to your local/Atlas connection string.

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

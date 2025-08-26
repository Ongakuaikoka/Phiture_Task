# Fantasy Store Team Builder

Minimal full-stack app that builds a 5-product **team** from **5 distinct categories** within a user budget.

**Stack:** FastAPI + Pydantic • Next.js (React + TypeScript) • Docker + Compose • Pytest

---

## Features
- Budgeted team of **5 items / 5 categories**
- **Value-optimized search** with budget utilization bonus
- **Fallback:** minimum-spend team + **greedy upgrades** (with optional category swaps)
- Frontend: budget input, loading state, toasts, **sorting (price/rating)**, **total cost**
- Dataset validation with Pydantic; tests run during backend image build

---

## Setup

```bash
docker-compose up --build
# Frontend: http://localhost:3000
# Backend:  http://localhost:8000
```

**Health:** `GET /health` → `{"status":"ok"}`

> Frontend uses `NEXT_PUBLIC_API_BASE` (set in `docker-compose.yml`) to reach the backend.

---

## API

`GET /team-builder?budget=<number>` → **TeamResponse**

```json
{
  "budget": 500,
  "total_price": 433,
  "products": [
    { "id": 1, "name": "Wireless Mouse", "category": "Electronics", "price": 25, "rating": 4.2 }
  ]
}
```

**Errors**
- `400` – infeasible request (too-low budget, not enough categories)
- `500` – invalid dataset (strict validation failure)

---

## Development

**Backend**
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
pytest -q
```

**Frontend**
```bash
cd frontend
npm install
npm run dev
```

---

## Design

The selector maximizes **value** while honoring budget and category diversity. The primary search enumerates 5-category combinations but prunes each category to **top‑K** candidates ranked by `rating + rating / price^α`. A **budget‑utilization bonus** gently favors solutions that use more of the budget without forcing full spend.

If nothing fits, a **fallback** constructs the **minimum‑spend** team: the cheapest item per category across the entire dataset (no pruning). From that feasible baseline, a greedy **upgrade** pass improves items within categories and can perform **category swaps** when replacing one category with another increases total value while staying under budget. Pydantic validates products (`price ≥ 0`, `0 ≤ rating ≤ 5`) up front to keep selection stable and errors clear.

This combination yields robust results for tiny and large budgets, avoids free/ultra‑cheap items dominating, remains explainable, and stays fast.

---

## Assumptions

- Exactly **5 products** from **5 different categories** must be returned.  
- Prices are non‑negative; ratings in **[0, 5]**.  
- Dataset lives in `backend/app/products.json`; strict validation can fail fast (500).  
- Frontend sorts client‑side; uses `total_price` from API when available.  
- No database; data is loaded in memory.

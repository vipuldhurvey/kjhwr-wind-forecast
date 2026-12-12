# Wind Forecast Accuracy Portal — January 2026


**Live demo:** https://kjhwr-wind-forecast.vercel.app
A decision-support web app for a UK energy utility buying wholesale electricity:
it shows the **latest wind-generation forecast that was actually available at the
moment of a purchase decision**, and **quantitatively evaluates forecast accuracy**
(MAE, RMSE, bias, P90 error, error by lead time, error distribution) for
national-level wind generation in January 2026.

## What it does
- **Decision-time view** — pick a purchase decision time; the app selects the most
  recent WINDFOR vintage published at or before that moment (no look-ahead bias)
  and plots it against actual generation, with a 24–96h horizon selector.
- **Accuracy analytics** — every cached forecast point is scored against the
  actual for its target hour: overall MAE / RMSE / bias / P90 absolute error,
  broken down by lead-time bucket (0–6h … 72–96h), plus an error histogram.
- **Decision table** — forecast vs actual vs signed error per target hour.
  Positive error = forecast over-predicted wind → buyer under-procures.

## Data (real, cached)
- Source: **Elexon BMRS API** (`data.elexon.co.uk`), fetched by `scripts/fetch_data.py`.
- Actuals: `FUELHH` filtered to `fuelType=WIND`, half-hourly, Jan 2026 (1,488 rows).
- Forecasts: `WINDFOR` (`startTime`, `publishTime`, `generation`), vintages published
  8×/day, trimmed to lead time ≤ 96h (14,631 points).
- The fetched dataset is cached in `data/dataset.json`, so the app runs fully
  offline and results are reproducible. Re-run `python3 scripts/fetch_data.py` to refresh.

## Finding worth noting
January 2026 forecasts over-predicted actuals by ~1.75 GW on average (bias),
with MAE ~2.1 GW growing with lead time. A buyer trusting the raw forecast
would systematically under-procure; a simple bias correction per lead-time
bucket is the obvious next step. (Caveat: FUELHH/WINDFOR coverage definitions
should be confirmed with the client before operational use.)

## Architecture
```
frontend/   React + Vite + Recharts dashboard (built to frontend/dist)
backend/    FastAPI (Python) — analytics API + serves the built frontend
  GET /api/meta       dataset provenance + available forecast vintages
  GET /api/series     latest vintage at decision_time + actuals (chart data)
  GET /api/accuracy   MAE/RMSE/bias/P90, by lead time, error distribution
  GET /api/table      decision table rows for the selected vintage
data/       cached Elexon dataset (JSON)
scripts/    fetch_data.py — reproducible data ingestion
Dockerfile / docker-compose.yml — single-container deployment
```
Key design choices: vintage-aware queries prevent look-ahead bias; forecasts are
scored at hourly resolution against the matching actual; analytics are computed
server-side so the frontend stays a thin, honest presentation layer.

## Run it
Docker (recommended):
```bash
docker compose up --build   # http://localhost:8000
```
Local development:
```bash
cd frontend && npm install && npm run build && cd ..
pip install -r backend/requirements.txt
uvicorn backend.main:app --port 8000   # http://localhost:8000
# or frontend dev server with API proxy: cd frontend && npm run dev
```

## Deployment
**Vercel (single project):** import this repo in Vercel and deploy — no extra
settings needed. `vercel.json` builds the frontend (`frontend/dist`, served
static with SPA fallback) and routes `/api/*` to `api/index.py`, a Python
serverless function exposing the same FastAPI app; `data/dataset.json` is
bundled into the function via `functions.includeFiles`, and root
`requirements.txt` provides FastAPI.

The Docker image is also deployable as-is to any container host
(`docker compose up --build`).

## AI assistance disclosure
AI tools (Muse, an AI assistant) were used to help design and write this
application — including the data-ingestion script, FastAPI analytics, React
dashboard, and this README — under the candidate's direction. All data is real
Elexon BMRS published data; no figures were fabricated.

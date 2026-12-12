"""Wind Forecast Accuracy Portal — FastAPI backend.
Serves cached Elexon BMRS Jan-2026 wind actuals/forecasts and accuracy analytics."""
import json, math, pathlib, statistics
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from fastapi import FastAPI, Query
from fastapi.staticfiles import StaticFiles

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "data" / "dataset.json").read_text())
ACTUALS = {a["startTime"]: a["generation"] for a in DATA["actuals"]}
FORECASTS = DATA["forecasts"]
def parse(s): return datetime.fromisoformat(s.replace("Z", "+00:00"))
for f in FORECASTS:
    f["_st"], f["_pt"] = parse(f["startTime"]), parse(f["publishTime"])
    f["lead_hours"] = round((f["_st"] - f["_pt"]).total_seconds() / 3600, 2)
PUBLISH_TIMES = sorted({f["publishTime"] for f in FORECASTS})
app = FastAPI(title="Wind Forecast Accuracy Portal")

@app.get("/api/meta")
def meta():
    return {**DATA["meta"], "publish_times": PUBLISH_TIMES,
            "actual_range": [DATA["actuals"][0]["startTime"], DATA["actuals"][-1]["startTime"]]}

@app.get("/api/series")
def series(decision_time: str = Query("2026-01-15T12:00:00Z"),
           horizon_hours: int = Query(48, ge=6, le=96)):
    """Latest forecast vintage available at decision_time + actuals around it."""
    dt = parse(decision_time)
    vintages = [p for p in PUBLISH_TIMES if parse(p) <= dt]
    if not vintages: return {"error": "No forecast published before decision time"}
    vintage = vintages[-1]
    fc = {f["startTime"]: f["generation"] for f in FORECASTS if f["publishTime"] == vintage}
    start = dt - timedelta(hours=24); end = dt + timedelta(hours=horizon_hours)
    points = []
    t = start.replace(minute=0, second=0, microsecond=0)
    while t <= end:
        key = t.strftime("%Y-%m-%dT%H:%M:%SZ")
        points.append({"time": key, "actual_mw": ACTUALS.get(key),
                       "forecast_mw": fc.get(key),
                       "error_mw": (fc[key] - ACTUALS[key]) if key in fc and key in ACTUALS else None})
        t += timedelta(hours=1)
    return {"decision_time": decision_time, "forecast_published": vintage,
            "horizon_hours": horizon_hours, "points": points}

def metrics(errors):
    if not errors: return {"n": 0, "mae_mw": None, "rmse_mw": None, "bias_mw": None, "p90_abs_mw": None}
    ae = sorted(abs(e) for e in errors)
    return {"n": len(errors), "mae_mw": round(statistics.mean(ae)),
            "rmse_mw": round(math.sqrt(statistics.mean([e*e for e in errors]))),
            "bias_mw": round(statistics.mean(errors)),
            "p90_abs_mw": round(ae[min(len(ae)-1, int(0.9*len(ae)))])}

BUCKETS = [(0,6),(6,12),(12,24),(24,48),(48,72),(72,96)]
@app.get("/api/accuracy")
def accuracy():
    by_bucket, all_err = defaultdict(list), []
    for f in FORECASTS:
        actual = ACTUALS.get(f["startTime"])
        if actual is None or f["lead_hours"] < 0: continue
        err = f["generation"] - actual; all_err.append(err)
        for lo, hi in BUCKETS:
            if lo <= f["lead_hours"] < hi: by_bucket[f"{lo}–{hi}h"].append(err)
    # Error distribution histogram (GW bins)
    hist = defaultdict(int)
    for e in all_err: hist[round(e/1000)] += 1
    return {"overall": metrics(all_err),
            "by_lead_time": [{"bucket": f"{lo}–{hi}h", **metrics(by_bucket[f"{lo}–{hi}h"])} for lo,hi in BUCKETS],
            "error_distribution": [{"error_gw": k, "count": hist[k]} for k in sorted(hist)],
            "mean_actual_mw": round(statistics.mean(ACTUALS.values())),
            "interpretation": "Bias > 0 means forecasts over-predict wind (buyer under-procures); "
                              "MAE/RMSE growth with lead time shows the cost of deciding earlier."}

@app.get("/api/table")
def table(decision_time: str = "2026-01-15T12:00:00Z", horizon_hours: int = 48):
    s = series(decision_time, horizon_hours)
    return {"forecast_published": s.get("forecast_published"),
            "rows": [p for p in s.get("points", []) if p["forecast_mw"] is not None][:72]}

dist = ROOT / "frontend" / "dist"
if dist.exists():
    app.mount("/", StaticFiles(directory=dist, html=True), name="static")

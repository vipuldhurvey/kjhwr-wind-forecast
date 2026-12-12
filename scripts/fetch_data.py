"""Fetch real Jan-2026 UK wind actuals (FUELHH) + forecasts (WINDFOR) from Elexon BMRS.
Caches trimmed JSON in data/ so the app runs offline."""
import json, urllib.request, pathlib
from datetime import datetime, timezone, timedelta
BASE="https://data.elexon.co.uk/bmrs/api/v1/datasets"
def get(url):
    with urllib.request.urlopen(url, timeout=60) as r: return json.load(r)["data"]
def fetch(dataset, start, end, extra=""):
    out, cur = [], start
    while cur < end:
        nxt = min(cur + timedelta(days=7), end)
        u = f"{BASE}/{dataset}?publishDateTimeFrom={cur:%Y-%m-%dT%H:%M:%SZ}&publishDateTimeTo={nxt:%Y-%m-%dT%H:%M:%SZ}{extra}&format=json"
        out += get(u); cur = nxt
    return out
jan1 = datetime(2026,1,1,tzinfo=timezone.utc); feb1 = datetime(2026,2,1,tzinfo=timezone.utc)
actuals = fetch("FUELHH", jan1, feb1+timedelta(days=1), "&fuelType=WIND")
actuals = sorted({a["startTime"]: {"startTime":a["startTime"],"generation":a["generation"]}
                  for a in actuals if jan1.isoformat().replace("+00:00","Z") <= a["startTime"] < feb1.isoformat().replace("+00:00","Z")}.values(),
                 key=lambda x:x["startTime"])
forecasts_raw = fetch("WINDFOR", jan1-timedelta(days=4), feb1)
forecasts=[]
for f in forecasts_raw:
    st=datetime.fromisoformat(f["startTime"].replace("Z","+00:00"))
    pt=datetime.fromisoformat(f["publishTime"].replace("Z","+00:00"))
    lead=(st-pt).total_seconds()/3600
    if jan1 <= st < feb1 and -1 <= lead <= 96:
        forecasts.append({"startTime":f["startTime"],"publishTime":f["publishTime"],"generation":f["generation"]})
forecasts.sort(key=lambda x:(x["publishTime"],x["startTime"]))
meta={"source":"Elexon BMRS API (data.elexon.co.uk)","datasets":["FUELHH fuelType=WIND","WINDFOR"],
      "period":"2026-01-01 to 2026-01-31 (UTC)","actual_rows":len(actuals),"forecast_rows":len(forecasts),
      "note":"Real published data, cached for offline use. Forecasts trimmed to lead time <=96h."}
pathlib.Path("data/dataset.json").write_text(json.dumps({"meta":meta,"actuals":actuals,"forecasts":forecasts}))
print(meta)

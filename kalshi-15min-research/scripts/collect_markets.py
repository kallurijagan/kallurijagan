import json, sys
from kapi import get, paginate
KEEP = ["ticker","event_ticker","open_time","close_time","floor_strike","expiration_value","result","volume_fp","volume","open_interest_fp","settlement_ts","status","strike_type","last_price_dollars","settlement_value_dollars"]
for series in sys.argv[1:]:
    live = paginate("/markets", "markets", {"series_ticker": series, "status": "settled", "limit": 1000})
    hist = paginate("/historical/markets", "markets", {"series_ticker": series, "limit": 1000})
    allm = {}
    for src, lst in (("hist", hist), ("live", live)):
        for m in lst:
            r = {k: m.get(k) for k in KEEP}; r["src"] = src
            allm[m["ticker"]] = r
    rows = sorted(allm.values(), key=lambda r: r["close_time"])
    with open(f"markets_{series}.jsonl", "w") as f:
        for r in rows: f.write(json.dumps(r) + "\n")
    print(series, "live", len(live), "hist", len(hist), "unique", len(rows), "first", rows[0]["close_time"] if rows else None, "last", rows[-1]["close_time"] if rows else None)

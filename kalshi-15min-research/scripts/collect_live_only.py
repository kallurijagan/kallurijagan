import json, sys
from kapi import paginate
KEEP = ["ticker","event_ticker","open_time","close_time","floor_strike","expiration_value","result","volume_fp","volume","open_interest_fp","settlement_ts","status","strike_type","last_price_dollars","settlement_value_dollars"]
for series in sys.argv[1:]:
    live = paginate("/markets", "markets", {"series_ticker": series, "status": "settled", "limit": 1000})
    rows = sorted(({**{k: m.get(k) for k in KEEP}, "src": "live"} for m in live), key=lambda r: r["close_time"])
    with open(f"markets_{series}.jsonl", "w") as f:
        for r in rows: f.write(json.dumps(r) + "\n")
    print(series, len(rows), flush=True)

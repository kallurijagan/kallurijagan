import requests, time, sys, os
from datetime import datetime, timezone, timedelta
s = requests.Session()
start = datetime(2025, 12, 10, 0, 0, tzinfo=timezone.utc)
end = datetime(2026, 12, 6, 10, 0, tzinfo=timezone.utc)
fn = "coinbase_btcusd_1m.csv"
seen_last = None
if os.path.exists(fn) and os.path.getsize(fn) > 0:
    last = open(fn).read().strip().split("\n")[-1].split(",")[0]
    start = datetime.fromtimestamp(int(last) + 60, tz=timezone.utc)
out = open(fn, "a")
cur = start; t0 = time.time(); nreq = 0
while cur < end:
    nxt = min(cur + timedelta(minutes=300), end)
    for i in range(8):
        try:
            r = s.get("https://api.exchange.coinbase.com/products/BTC-USD/candles",
                      params={"granularity": 60, "start": cur.isoformat(), "end": (nxt - timedelta(seconds=1)).isoformat()}, timeout=60)
            if r.status_code == 200: break
            time.sleep(1.5 * (i + 1))
        except Exception:
            time.sleep(1.5 * (i + 1))
    else:
        print("FAILED at", cur, flush=True); sys.exit(1)
    rows = sorted(r.json())  # [time, low, high, open, close, volume]
    for row in rows:
        out.write(",".join(str(x) for x in row) + "\n")
    out.flush(); nreq += 1
    if nreq % 100 == 0: print(f"coinbase {cur.isoformat()} req={nreq} {time.time()-t0:.0f}s", flush=True)
    cur = nxt
    time.sleep(0.22)
print("coinbase FINISHED", nreq, flush=True)

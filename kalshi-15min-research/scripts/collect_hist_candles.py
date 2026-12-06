import json, sys, time, os
from datetime import datetime
from kapi import get
def ts(x): return int(datetime.fromisoformat(x.replace("Z","+00:00")).timestamp())
series = sys.argv[1]
W = int(sys.argv[2]) if len(sys.argv) > 2 else 0
NW = int(sys.argv[3]) if len(sys.argv) > 3 else 1
rows = [json.loads(l) for l in open(f"markets_{series}.jsonl")]
rows = [r for r in rows if r["open_time"] and r["close_time"] and r["src"] == "hist"]
import glob
fn = f"candles_hist_{series}_w{W}.csv" if NW > 1 else f"candles_hist_{series}.csv"
dn = fn.replace(".csv", ".done")
done = set()
for f_ in glob.glob(f"candles_hist_{series}*.done"):
    done |= set(l.strip() for l in open(f_))
rows = [r for i, r in enumerate(rows) if r["ticker"] not in done and i % NW == W]
new = not os.path.exists(fn) or os.path.getsize(fn) == 0
out = open(fn, "a"); donef = open(dn, "a")
if new: out.write("ticker,k,yb_o,yb_h,yb_l,yb_c,ya_o,ya_h,ya_l,ya_c,p_o,p_h,p_l,p_c,p_mean,vol,oi\n")
def g(c, a, b):
    x = c.get(a) or {}
    v = x.get(b + "_dollars", x.get(b))
    return "" if v is None else v
t0 = time.time()
for i, r in enumerate(rows):
    o = ts(r["open_time"])
    try:
        d = get(f"/historical/markets/{r['ticker']}/candlesticks", {"start_ts": o - 60, "end_ts": ts(r["close_time"]) + 60, "period_interval": 1})
    except Exception as e:
        print("ERR", r["ticker"], e, flush=True); continue
    for c in d.get("candlesticks", []):
        k = (c["end_period_ts"] - o) // 60
        vals = [g(c,"yes_bid","open"), g(c,"yes_bid","high"), g(c,"yes_bid","low"), g(c,"yes_bid","close"),
                g(c,"yes_ask","open"), g(c,"yes_ask","high"), g(c,"yes_ask","low"), g(c,"yes_ask","close"),
                g(c,"price","open"), g(c,"price","high"), g(c,"price","low"), g(c,"price","close"), g(c,"price","mean"),
                c.get("volume_fp", c.get("volume", "")), c.get("open_interest_fp", c.get("open_interest", ""))]
        out.write(",".join([r["ticker"], str(k)] + [str(v) for v in vals]) + "\n")
    donef.write(r["ticker"] + "\n")
    if i % 200 == 0:
        out.flush(); donef.flush()
        print(f"{series} hist w{W}: {i}/{len(rows)} {time.time()-t0:.0f}s", flush=True)
out.flush(); donef.flush()
print(f"{series} hist FINISHED {len(rows)} in {time.time()-t0:.0f}s", flush=True)

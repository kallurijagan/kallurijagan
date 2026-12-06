import json, sys, time, os
from datetime import datetime
from kapi import get

def ts(x): return int(datetime.fromisoformat(x.replace("Z","+00:00")).timestamp())
series = sys.argv[1]
rows = [json.loads(l) for l in open(f"markets_{series}.jsonl")]
rows = [r for r in rows if r["open_time"] and r["close_time"] and r["src"] == "live"]
rows.sort(key=lambda r: r["open_time"])
done = set()
if os.path.exists(f"candles_{series}.done"):
    done = set(l.strip() for l in open(f"candles_{series}.done"))
rows = [r for r in rows if r["ticker"] not in done]
out = open(f"candles_{series}.csv", "a")
donef = open(f"candles_{series}.done", "a")
if os.path.getsize(f"candles_{series}.csv") == 0:
    out.write("ticker,k,yb_o,yb_h,yb_l,yb_c,ya_o,ya_h,ya_l,ya_c,p_o,p_h,p_l,p_c,p_mean,vol,oi\n")

def g(c, a, b):
    x = c.get(a) or {}
    v = x.get(b + "_dollars", x.get(b))
    return "" if v is None else v

def flush(batch):
    st = min(ts(r["open_time"]) for r in batch) - 60
    en = max(ts(r["close_time"]) for r in batch) + 60
    d = get("/markets/candlesticks", {"market_tickers": ",".join(r["ticker"] for r in batch),
             "start_ts": st, "end_ts": en, "period_interval": 1})
    got = {m["market_ticker"]: m.get("candlesticks", []) for m in d.get("markets", [])}
    for r in batch:
        o = ts(r["open_time"])
        for c in got.get(r["ticker"], []):
            k = (c["end_period_ts"] - o) // 60
            vals = [g(c,"yes_bid","open"), g(c,"yes_bid","high"), g(c,"yes_bid","low"), g(c,"yes_bid","close"),
                    g(c,"yes_ask","open"), g(c,"yes_ask","high"), g(c,"yes_ask","low"), g(c,"yes_ask","close"),
                    g(c,"price","open"), g(c,"price","high"), g(c,"price","low"), g(c,"price","close"), g(c,"price","mean"),
                    c.get("volume_fp", c.get("volume", "")), c.get("open_interest_fp", c.get("open_interest", ""))]
            out.write(",".join([r["ticker"], str(k)] + [str(v) for v in vals]) + "\n")
        donef.write(r["ticker"] + "\n")
    out.flush(); donef.flush()

batch = []; n = 0; t0 = time.time()
for r in rows:
    cand = batch + [r]
    st = min(ts(x["open_time"]) for x in cand) - 60
    en = max(ts(x["close_time"]) for x in cand) + 60
    if len(cand) > 100 or len(cand) * ((en - st) // 60 + 2) > 9800:
        flush(batch); n += len(batch); batch = [r]
        if (n // len(cand)) % 40 == 0:
            print(f"{series}: {n}/{len(rows)} done, {time.time()-t0:.0f}s", flush=True)
    else:
        batch = cand
if batch: flush(batch); n += len(batch)
print(f"{series}: FINISHED {n} markets in {time.time()-t0:.0f}s", flush=True)

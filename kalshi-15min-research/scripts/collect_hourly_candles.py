import json, time
from datetime import datetime
from kapi import get
def ts(x): return int(datetime.fromisoformat(x.replace("Z","+00:00")).timestamp())
pairs = json.load(open("hourly_pairs.json"))
pairs.sort(key=lambda p: p["close"])
print("pairs", len(pairs), "first", pairs[0]["close"], "last", pairs[-1]["close"], flush=True)
out = open("candles_hourly_pairs.csv", "w")
out.write("ticker,k,yb_o,yb_h,yb_l,yb_c,ya_o,ya_h,ya_l,ya_c,p_o,p_h,p_l,p_c,p_mean,vol,oi\n")
def g(c, a, b):
    x = c.get(a) or {}
    v = x.get(b + "_dollars", x.get(b)); return "" if v is None else v
def fetch(tick):
    st = min(tick.values()) - 60; en = max(tick.values()) + 16 * 60
    d = get("/markets/candlesticks", {"market_tickers": ",".join(tick), "start_ts": st, "end_ts": en, "period_interval": 1})
    for mk in d.get("markets", []):
        o = tick[mk["market_ticker"]]
        for c in mk.get("candlesticks", []):
            k = (c["end_period_ts"] - o) // 60
            if k < 0 or k > 16: continue
            vals = [g(c,"yes_bid","open"), g(c,"yes_bid","high"), g(c,"yes_bid","low"), g(c,"yes_bid","close"),
                    g(c,"yes_ask","open"), g(c,"yes_ask","high"), g(c,"yes_ask","low"), g(c,"yes_ask","close"),
                    g(c,"price","open"), g(c,"price","high"), g(c,"price","low"), g(c,"price","close"), g(c,"price","mean"),
                    c.get("volume_fp", ""), c.get("open_interest_fp", "")]
            out.write(",".join([mk["market_ticker"], str(k)] + [str(v) for v in vals]) + "\n")
    out.flush()
tick = {}; n = 0
for p in pairs:
    new = {p[s]: ts(p["open"]) for s in ("lo", "hi") if p[s]}
    cand = dict(tick); cand.update(new)
    if cand:
        st = min(cand.values()) - 60; en = max(cand.values()) + 16 * 60
        if len(cand) > 100 or len(cand) * ((en - st) // 60 + 2) > 9500:
            fetch(tick); n += 1; tick = dict(new)
            if n % 25 == 0: print("req", n, p["close"], flush=True)
            continue
    tick = cand
if tick: fetch(tick)
print("hourly FINISHED", flush=True)

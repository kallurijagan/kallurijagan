import json, sys, time, bisect
from datetime import datetime
from kapi import get, paginate
def ts(x): return int(datetime.fromisoformat(x.replace("Z","+00:00")).timestamp())
hm = paginate("/markets", "markets", {"series_ticker": "KXBTCD", "status": "settled", "limit": 1000})
print("KXBTCD settled live markets:", len(hm), flush=True)
by_close = {}
for m in hm:
    if m.get("floor_strike") is None: continue
    by_close.setdefault(m["close_time"], []).append(m)
q = [json.loads(l) for l in open("markets_KXBTC15M.jsonl")]
q = [r for r in q if r["src"] == "live" and r["close_time"].endswith(":00:00Z") and r["floor_strike"] is not None]
pairs = []
for r in q:
    lst = by_close.get(r["close_time"])
    if not lst: continue
    lst = sorted(lst, key=lambda m: m["floor_strike"])
    ks = [m["floor_strike"] for m in lst]
    S = float(r["floor_strike"])
    i = bisect.bisect_left(ks, S)
    lo = lst[i-1] if i > 0 else None
    hi = lst[i] if i < len(lst) else None
    pairs.append({"q": r["ticker"], "close": r["close_time"], "open": r["open_time"], "S": S, "y": r["result"],
                  "lo": lo["ticker"] if lo else None, "K_lo": lo["floor_strike"] if lo else None, "lo_res": lo["result"] if lo else None,
                  "hi": hi["ticker"] if hi else None, "K_hi": hi["floor_strike"] if hi else None, "hi_res": hi["result"] if hi else None})
json.dump(pairs, open("hourly_pairs.json", "w"))
print("pairs:", len(pairs), "with both:", sum(1 for p in pairs if p["lo"] and p["hi"]), flush=True)
# fetch candles for hourly markets during the 15m window (batch: group 8 consecutive hours)
out = open("candles_hourly_pairs.csv", "w")
out.write("ticker,k,yb_o,yb_h,yb_l,yb_c,ya_o,ya_h,ya_l,ya_c,p_o,p_h,p_l,p_c,p_mean,vol,oi\n")
def g(c, a, b):
    x = c.get(a) or {}
    v = x.get(b + "_dollars", x.get(b)); return "" if v is None else v
pairs.sort(key=lambda p: p["close"])
G = 8
for j in range(0, len(pairs), G):
    grp = pairs[j:j+G]
    tick = {}
    for p in grp:
        for side in ("lo", "hi"):
            if p[side]: tick[p[side]] = ts(p["open"])
    if not tick: continue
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
    if (j // G) % 25 == 0: print("hourly candles", j, "/", len(pairs), flush=True)
print("hourly FINISHED", flush=True)

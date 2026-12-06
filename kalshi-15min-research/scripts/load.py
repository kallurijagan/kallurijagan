import pandas as pd, numpy as np, json, glob, os
D = os.environ.get("KALSHI_DATA", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data"))
COLS = ["yb_o","yb_h","yb_l","yb_c","ya_o","ya_h","ya_l","ya_c","p_o","p_h","p_l","p_c","p_mean","vol","oi"]

def load(series, which=("live","hist")):
    m = pd.read_json(f"{D}/markets_{series}.jsonl", lines=True, dtype=False)
    m = m[m["src"].isin(which)].copy()
    m["open_ts"] = pd.to_datetime(m["open_time"], utc=True)
    m["close_ts"] = pd.to_datetime(m["close_time"], utc=True)
    m["y"] = (m["result"] == "yes").astype(int)
    m["strike"] = pd.to_numeric(m["floor_strike"], errors="coerce")
    m["expv"] = pd.to_numeric(m["expiration_value"], errors="coerce")
    m["volume"] = pd.to_numeric(m["volume_fp"], errors="coerce").fillna(pd.to_numeric(m["volume"], errors="coerce"))
    files = []
    if "live" in which: files += [f"{D}/candles_{series}.csv"]
    if "hist" in which: files += glob.glob(f"{D}/candles_hist_{series}*.csv")
    c = pd.concat([pd.read_csv(f, dtype={"ticker": str}) for f in files if os.path.getsize(f) > 0], ignore_index=True)
    c = c.drop_duplicates(["ticker","k"])
    return m.reset_index(drop=True), c

def to_matrix(m, c, kmax=16):
    """Return dict of arrays [n_markets, kmax+1] indexed by k (minutes elapsed at candle close)."""
    idx = {t: i for i, t in enumerate(m["ticker"])}
    c = c[c["ticker"].isin(idx) & (c["k"] >= 0) & (c["k"] <= kmax)]
    rows = c["ticker"].map(idx).values; ks = c["k"].values.astype(int)
    out = {}
    for col in COLS:
        a = np.full((len(m), kmax + 1), np.nan)
        a[rows, ks] = pd.to_numeric(c[col], errors="coerce").values
        out[col] = a
    return out

def fee_per_contract(p):
    return 0.07 * p * (1 - p)

def fee_order(n, p):
    return np.ceil(0.07 * n * p * (1 - p) * 100 - 1e-9) / 100

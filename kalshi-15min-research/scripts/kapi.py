"""Small polite client for Kalshi public market data (read-only GETs)."""
import time, requests, json
B = "https://api.elections.kalshi.com/trade-api/v2"
_s = requests.Session()
_last = [0.0]
MIN_GAP = 0.12  # <= ~8 req/s

def get(path, params=None, tries=8):
    for i in range(tries):
        gap = time.time() - _last[0]
        if gap < MIN_GAP: time.sleep(MIN_GAP - gap)
        _last[0] = time.time()
        try:
            r = _s.get(B + path, params=params, timeout=60)
        except Exception as e:
            time.sleep(1.5 * (i + 1)); continue
        if r.status_code == 200:
            return r.json()
        if r.status_code == 429 or r.status_code >= 500:
            ra = r.headers.get("Retry-After")
            time.sleep(float(ra) if ra else 1.5 * (i + 1)); continue
        raise RuntimeError(f"{r.status_code} {path} {params} {r.text[:300]}")
    raise RuntimeError(f"gave up {path} {params}")

def paginate(path, key, params):
    params = dict(params); out = []
    while True:
        d = get(path, params)
        out.extend(d.get(key, []))
        c = d.get("cursor")
        if not c or not d.get(key): break
        params["cursor"] = c
    return out

import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from load import *

def fav_trades(m, X, k1, k2, a, b, target=1.0, max_spread=0.03):
    """First minute k in [k1,k2] where the favourite's ask is in [a,b] -> buy N so a win nets ~target."""
    y = m["y"].values
    n = len(m)
    entered = np.zeros(n, bool); price = np.full(n, np.nan); side = np.zeros(n, int); kk = np.zeros(n, int)
    for k in range(k1, k2 + 1):
        ya = X["ya_c"][:, k]; yb = X["yb_c"][:, k]
        ok = ~np.isnan(ya) & ~np.isnan(yb) & (ya - yb <= max_spread) & (ya < 1) & (yb > 0)
        yes_fav = ya >= (1 - yb)
        ask = np.where(yes_fav, ya, 1 - yb)
        cond = ok & ~entered & (ask >= a) & (ask <= b)
        price[cond] = ask[cond]; side[cond] = np.where(yes_fav[cond], 1, 0); kk[cond] = k; entered |= cond
    t = m.loc[entered, ["ticker", "open_ts", "y"]].copy()
    t["k"] = kk[entered]; t["price"] = price[entered]; t["side"] = side[entered]
    t["win"] = (t["side"] == t["y"]).astype(int)
    fpc = fee_per_contract(t["price"].values)
    t["N"] = np.ceil(target / (1 - t["price"].values - fpc))
    t["fee"] = fee_order(t["N"].values, t["price"].values)
    t["pnl"] = t["N"] * (t["win"] - t["price"]) - t["fee"]
    t["pnl1"] = (t["win"] - t["price"]) - fpc   # per contract
    return t

def summarize(t, nwin, label=""):
    if len(t) == 0:
        return {"label": label, "trades": 0}
    pnl = t["pnl"].values
    cum = np.cumsum(pnl); dd = (cum - np.maximum.accumulate(np.concatenate([[0], cum]))[1:]).min()
    days = t["open_ts"].dt.floor("D")
    daily = t.groupby(days)["pnl"].sum()
    return {"label": label, "windows": nwin, "trades": len(t), "trade_rate": round(len(t) / nwin, 3),
            "win%": round(100 * t["win"].mean(), 2), "avg_price": round(t["price"].mean(), 4),
            "breakeven_win%": round(100 * (t["price"] + fee_per_contract(t["price"])).mean(), 2),
            "ev_c_per_contract": round(100 * t["pnl1"].mean(), 3),
            "avg_pnl_per_trade$": round(pnl.mean(), 3), "total$": round(pnl.sum(), 1),
            "per_window$": round(pnl.sum() / nwin, 3), "avg_stake$": round((t["N"] * t["price"]).mean(), 1),
            "max_dd$": round(dd, 1), "worst_day$": round(daily.min(), 1), "best_day$": round(daily.max(), 1),
            "pct_days_pos": round(100 * (daily > 0).mean(), 1)}

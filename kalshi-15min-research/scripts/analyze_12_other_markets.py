import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fav import *
pd.set_option("display.width", 250)
rows = []
for series in ["KXBTC15M", "KXGOLD15M", "KXETH15M", "KXSOL15M", "KXSILVER15M"]:
    m, c = load(series, ("live",)); X = to_matrix(m, c)
    have = ~np.isnan(X["ya_c"][:, 5]); m = m[have].reset_index(drop=True); X = {k: v[have] for k, v in X.items()}
    for rule in [(5, 8, 0.95, 0.97), (5, 12, 0.95, 0.99), (8, 11, 0.97, 0.99), (12, 14, 0.95, 0.99)]:
        t = fav_trades(m, X, *rule)
        x = t["pnl1"].values
        rows.append({"series": series, "rule": f"k{rule[0]}-{rule[1]} {rule[2]}-{rule[3]}", "windows": len(m), "trades": len(t),
                     "win%": round(100 * t["win"].mean(), 2), "ev_c": round(100 * x.mean(), 3),
                     "t": round(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))), 2), "per_window$": round(t["pnl"].sum() / len(m), 3)})
    # longshot side: buying 1-5c contracts at minute 8
    ya = X["ya_c"][:, 8]; yb = X["yb_c"][:, 8]; y = m["y"].values
    p = np.concatenate([ya, 1 - yb]); w = np.concatenate([y, 1 - y]).astype(float)
    ok = (p >= 0.01) & (p <= 0.05)
    rows.append({"series": series, "rule": "LONGSHOT 1-5c at min 8", "windows": len(m), "trades": int(ok.sum()), "win%": round(100*w[ok].mean(),2),
                 "ev_c": round(100*(w[ok] - p[ok] - fee_per_contract(p[ok])).mean(),3), "t": np.nan, "per_window$": np.nan})
print(pd.DataFrame(rows).to_string(index=False))

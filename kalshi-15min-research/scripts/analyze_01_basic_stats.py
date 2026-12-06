import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from load import *
for series in ["KXBTC15M", "KXGOLD15M"]:
    m, c = load(series, ("live",))
    X = to_matrix(m, c)
    print("=====", series, "markets", len(m), "candle rows", len(c))
    print("k distribution:", c["k"].value_counts().sort_index().to_dict())
    print("P(yes) =", m["y"].mean().round(4), " n =", len(m))
    # spread and price at each minute
    for k in [1, 2, 5, 8, 10, 12, 13, 14, 15]:
        ya, yb = X["ya_c"][:, k], X["yb_c"][:, k]
        ok = ~np.isnan(ya) & ~np.isnan(yb) & (ya < 1) & (yb > 0)
        sp = (ya - yb)[ok]
        print(f" k={k:2d} have={ok.mean():.2f} spread median={np.median(sp)*100:.1f}c mean={sp.mean()*100:.2f}c  mid median={np.median(((ya+yb)/2)[ok]):.2f}")
    # check strike chaining: strike of next = expv of previous?
    mm = m.sort_values("open_ts")
    nxt = mm["strike"].shift(-1).values; ev = mm["expv"].values
    same = np.isclose(nxt[:-1], ev[:-1])
    print(" strike(next) == expv(prev):", np.nanmean(same).round(3))
    # volume
    print(" volume per window median", mm["volume"].median(), "mean", mm["volume"].mean().round(0))

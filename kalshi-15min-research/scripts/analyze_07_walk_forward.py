import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fav import *
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
series = sys.argv[1]; split = pd.Timestamp(sys.argv[2], tz="UTC")
m, c = load(series, ("live", "hist")); X = to_matrix(m, c)
have = ~np.isnan(X["ya_c"][:, 5])
m = m[have].reset_index(drop=True); X = {k: v[have] for k, v in X.items()}
tr = (m["open_ts"] < split).values; te = ~tr
print(f"== {series}: windows with candles {len(m)}; train {tr.sum()} (< {split.date()}), test {te.sum()}")
grid = []
for (k1, k2) in [(3, 6), (5, 8), (6, 10), (8, 11), (10, 12), (12, 14), (5, 12)]:
    for (a, b) in [(0.90, 0.95), (0.93, 0.97), (0.95, 0.97), (0.95, 0.99), (0.97, 0.99), (0.97, 0.995), (0.99, 0.999)]:
        t = fav_trades(m, X, k1, k2, a, b)
        is_tr = t.index.isin(np.where(tr)[0])
        s_tr = summarize(t[is_tr], tr.sum(), f"k{k1}-{k2} {a}-{b}")
        s_te = summarize(t[~is_tr], te.sum(), f"k{k1}-{k2} {a}-{b}")
        # t-stat of per-contract EV
        def tstat(x): return x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 2 else np.nan
        grid.append({"rule": s_tr["label"],
                     "tr_trades": s_tr.get("trades"), "tr_win%": s_tr.get("win%"), "tr_ev_c": s_tr.get("ev_c_per_contract"), "tr_t": round(tstat(t[is_tr]["pnl1"].values), 2), "tr_$/win": s_tr.get("per_window$"),
                     "te_trades": s_te.get("trades"), "te_win%": s_te.get("win%"), "te_ev_c": s_te.get("ev_c_per_contract"), "te_t": round(tstat(t[~is_tr]["pnl1"].values), 2), "te_$/win": s_te.get("per_window$"), "te_maxdd": s_te.get("max_dd$")})
g = pd.DataFrame(grid)
print(g.to_string(index=False))
best = g.sort_values("tr_t", ascending=False).head(5)
print("\nTop-5 rules chosen on TRAIN (by t-stat) and how they did on TEST:")
print(best[["rule","tr_ev_c","tr_t","te_trades","te_win%","te_ev_c","te_t","te_$/win","te_maxdd"]].to_string(index=False))

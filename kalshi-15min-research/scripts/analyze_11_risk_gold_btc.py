import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fav import *
rng = np.random.default_rng(7)
def daily(series, rule, start=None):
    m, c = load(series, ("live", "hist")); X = to_matrix(m, c)
    have = ~np.isnan(X["ya_c"][:, 5]); m = m[have].reset_index(drop=True); X = {k: v[have] for k, v in X.items()}
    t = fav_trades(m, X, *rule)
    if start: t = t[t["open_ts"] >= pd.Timestamp(start, tz="UTC")]
    d = t.groupby(t["open_ts"].dt.floor("D")).agg(pnl=("pnl", "sum"), stake_max=("N", "max"), trades=("pnl", "size"))
    return t, d
tg, dg = daily("KXGOLD15M", (5, 12, 0.95, 0.99))
tb, db = daily("KXBTC15M", (5, 8, 0.95, 0.97), start="2026-08-01")
days = pd.date_range("2026-08-01", "2026-12-05", freq="D", tz="UTC")
dg = dg["pnl"].reindex(days, fill_value=0.0); db = db["pnl"].reindex(days, fill_value=0.0)
both = dg + db
print("Daily P&L at W=$1 per win (Aug 1 - Dec 5, 2026):")
for name, s in [("gold", dg), ("btc", db), ("gold+btc", both)]:
    print(f"  {name:9s} mean ${s.mean():6.2f}/day  sd ${s.std():6.2f}  worst ${s.min():7.2f}  best ${s.max():6.2f}  %days>0 {100*(s>0).mean():.0f}%")
print("Loss size per losing trade at W=$1: gold ~$%.0f, btc ~$%.0f" % ((tg.loc[tg.win==0, "pnl"]).mean(), (tb.loc[tb.win==0, "pnl"]).mean()))
# Monte Carlo: block bootstrap of days (5-day blocks), 30 and 90 day horizons, several W and bankrolls
vals = both.values
def sim(W, bank, horizon, n=20000, block=5):
    out = np.empty(n); ruin = np.zeros(n, bool); mdd = np.empty(n)
    nb = int(np.ceil(horizon / block))
    for i in range(n):
        starts = rng.integers(0, len(vals) - block, nb)
        path = np.concatenate([vals[s:s + block] for s in starts])[:horizon] * W
        eq = bank + np.cumsum(path)
        out[i] = eq[-1] - bank
        peak = np.maximum.accumulate(np.concatenate([[bank], eq]))
        mdd[i] = (np.concatenate([[bank], eq]) - peak).min()
        ruin[i] = (eq <= bank * 0.5).any()
    return out, ruin, mdd
print("\nMonte Carlo (gold+btc rules, bootstrapped days). W = dollars net per winning trade:")
print(f"{'W':>4} {'bank':>6} {'days':>4} | {'median P&L':>10} {'5th pct':>8} {'95th pct':>8} {'P(lose money)':>13} {'P(drawdown hits -50% bank)':>27} {'median max DD':>13}")
for W in [1, 2, 4, 8]:
    for bank in [500, 1000, 2000]:
        for horizon in [30, 90]:
            o, r, dd = sim(W, bank, horizon, n=4000)
            print(f"{W:4d} {bank:6d} {horizon:4d} | {np.median(o):10.0f} {np.percentile(o,5):8.0f} {np.percentile(o,95):8.0f} {100*(o<0).mean():12.1f}% {100*r.mean():26.1f}% {np.median(dd):13.0f}")

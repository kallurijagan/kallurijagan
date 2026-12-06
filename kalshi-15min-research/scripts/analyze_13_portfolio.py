import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fav import *
rng = np.random.default_rng(11)
def trades(series, rule, which=("live","hist")):
    m, c = load(series, which); X = to_matrix(m, c)
    have = ~np.isnan(X["ya_c"][:, 5]); m = m[have].reset_index(drop=True); X = {k: v[have] for k, v in X.items()}
    return fav_trades(m, X, *rule), m
def portfolio(spec, start, end):
    days = pd.date_range(start, end, freq="D", tz="UTC")
    D = {}; info = []
    for series, rule, which in spec:
        t, m = trades(series, rule, which)
        t = t[(t["open_ts"] >= days[0]) & (t["open_ts"] < days[-1] + pd.Timedelta("1D"))]
        mm = m[(m["open_ts"] >= days[0]) & (m["open_ts"] < days[-1] + pd.Timedelta("1D"))]
        D[series] = t
        info.append((series, len(mm), len(t), t["pnl"].mean(), (t["N"]*t["price"]).mean()))
    return D, days, info
def daily_matrix(D, days, haircut_c=0.0):
    cols = []
    for s, t in D.items():
        p = t["pnl"] - haircut_c / 100 * t["N"]
        cols.append(p.groupby(t["open_ts"].dt.floor("D")).sum().reindex(days, fill_value=0.0).values)
    return np.vstack(cols).T  # days x markets
def mc(daily, W, bank, horizon=30, n=4000, block=5):
    v = daily.sum(axis=1)
    out = np.empty(n); hit = np.zeros(n, bool)
    nb = int(np.ceil(horizon / block))
    for i in range(n):
        st = rng.integers(0, len(v) - block, nb)
        path = np.concatenate([v[s:s+block] for s in st])[:horizon] * W
        eq = bank + np.cumsum(path); out[i] = eq[-1] - bank; hit[i] = (eq <= bank / 2).any()
    return out, hit
specs = {
 "A: gold + BTC (Aug 1 - Dec 5)": ([("KXGOLD15M", (5,12,0.95,0.99), ("live","hist")), ("KXBTC15M", (5,8,0.95,0.97), ("live","hist"))], "2026-08-01", "2026-12-05"),
 "B: gold + BTC + ETH + SOL + silver (Oct 7 - Dec 5)": ([("KXGOLD15M", (5,12,0.95,0.99), ("live",)), ("KXBTC15M", (5,8,0.95,0.97), ("live",)),
       ("KXETH15M", (8,11,0.97,0.99), ("live",)), ("KXSOL15M", (8,11,0.97,0.99), ("live",)), ("KXSILVER15M", (8,11,0.97,0.99), ("live",))], "2026-10-07", "2026-12-05"),
}
for name, (spec, a, b) in specs.items():
    D, days, info = portfolio(spec, a, b)
    print(f"===== Portfolio {name}")
    for s, nw, nt, avg, stake in info:
        print(f"   {s:12s} windows {nw:5d} trades {nt:5d} ({100*nt/nw:4.1f}% of windows)  avg P&L/trade at W=1: ${avg:.3f}  avg stake ${stake:.0f}")
    slots = len(days) * 96
    for hc, label in [(0.0, "backtest edge"), (None, "edge HALVED")]:
        if hc is None:
            # haircut = half the realized avg EV per contract of each market
            allt = pd.concat(D.values()); hc = 50 * allt["pnl1"].mean() * 100 / 100  # half of mean EV in cents
            hc = round(0.5 * 100 * allt["pnl1"].mean(), 3)
        dm = daily_matrix(D, days, hc)
        v = dm.sum(axis=1)
        print(f"  [{label}{'' if hc == 0 else f', minus {hc:.2f}c/contract'}] W=1: ${v.mean():.2f}/day (sd ${v.std():.2f}, worst ${v.min():.1f}); per 15-min slot ${v.sum()/slots:.3f}")
        for W in [1, 2, 3, 4]:
            line = f"     W=${W}: ${W*v.mean():6.1f}/day, per traded window ${W*sum(t['pnl'].sum()-hc/100*t['N'].sum() for t in D.values())/sum(len(t) for t in D.values()):.2f} |"
            for bank in [500, 1000, 2000]:
                o, h = mc(dm, W, bank)
                line += f" bank ${bank}: 30d median {np.median(o):+6.0f}, 5th pct {np.percentile(o,5):+6.0f}, P(-50% DD) {100*h.mean():4.1f}% |"
            print(line)

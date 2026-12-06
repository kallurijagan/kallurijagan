import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fav import *
pd.set_option("display.width", 250)
out = {}
for series in ["KXBTC15M", "KXGOLD15M"]:
    m, c = load(series, ("live", "hist")); X = to_matrix(m, c)
    have = ~np.isnan(X["ya_c"][:, 1]); m = m[have].reset_index(drop=True); X = {k: v[have] for k, v in X.items()}
    y = m["y"].values.astype(float); n = len(m)
    days = (m["open_ts"].max() - m["open_ts"].min()).days + 1
    print(f"===== {series}: {n} windows over {days} days ({m['open_ts'].min().date()} to {m['open_ts'].max().date()}); UP won {100*y.mean():.1f}%")
    # 1) buy every window at the end of minute 1: always UP, always DOWN, always the favourite
    for name, side in [("always UP", np.ones(n, bool)), ("always DOWN", np.zeros(n, bool)), ("favourite at min 1", X["ya_c"][:,1] >= 1 - X["yb_c"][:,1])]:
        p = np.where(side, X["ya_c"][:, 1], 1 - X["yb_c"][:, 1]); w = np.where(side, y, 1 - y)
        ok = ~np.isnan(p) & (p > 0.02) & (p < 0.98)
        N = np.ceil(1 / (1 - p[ok] - fee_per_contract(p[ok])))
        pnl = N * (w[ok] - p[ok]) - fee_order(N, p[ok])
        print(f"   buy-every-window [{name:18s}] avg price {p[ok].mean():.3f} win {100*w[ok].mean():.1f}% EV {100*(w[ok]-p[ok]-fee_per_contract(p[ok])).mean():+.2f}c/contract | sized $1/win: {pnl.mean():+.3f} $/window, {pnl.sum()/days:+.1f} $/day, worst day {pd.Series(pnl).groupby(m.loc[ok,'open_ts'].dt.floor('D').values).sum().min():.0f}")
    # 2) existing paper bot: 20 UP + 20 DOWN limit at 37c for minutes 1..14 (taker model like the bot), :45 windows skipped
    L = 0.37
    fy = np.nanmin(X["ya_l"][:, 1:15], axis=1) <= L; fn = np.nanmax(X["yb_h"][:, 1:15], axis=1) >= 1 - L
    et = m["open_ts"].dt.tz_convert("America/Chicago").dt.minute.values != 45
    pnl = (np.where(fy, 20 * (y - L) - fee_order(20, L), 0) + np.where(fn, 20 * ((1 - y) - L) - fee_order(20, L), 0))[et]
    print(f"   existing 37c two-sided bot (20/side, taker model, :45 skipped): {pnl.mean():+.3f} $/window, {pnl.sum()/days:+.1f} $/day, total {pnl.sum():+.0f} $ over the period")
    # 3) calibration pooled over minutes 5..12
    bins = [0, .05, .25, .45, .55, .75, .95, .99, 1.0]
    P, Wn = [], []
    for k in range(5, 13):
        P += [X["ya_c"][:, k], 1 - X["yb_c"][:, k]]; Wn += [y, 1 - y]
    P = np.concatenate(P); Wn = np.concatenate(Wn); ok = ~np.isnan(P) & (P > 0.001) & (P < 0.999)
    df = pd.DataFrame({"b": pd.cut(P[ok], bins), "p": P[ok], "w": Wn[ok]})
    g = df.groupby("b", observed=True).agg(n=("w","size"), price=("p","mean"), win=("w","mean"))
    g["ev_gross_c"] = 100 * (g["win"] - g["price"]); g["fee_c"] = 100 * fee_per_contract(g["price"]); g["ev_net_c"] = g["ev_gross_c"] - g["fee_c"]
    print("   price vs outcome, pooled over minutes 5-12 (buying at the ask):")
    print(g.round(3).to_string())

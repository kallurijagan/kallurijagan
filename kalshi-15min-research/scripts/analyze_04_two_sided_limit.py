import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from load import *
series = sys.argv[1]; which = tuple(sys.argv[2].split(",")) if len(sys.argv) > 2 else ("live",)
m, c = load(series, which)
X = to_matrix(m, c); y = m["y"].values.astype(float)
have = ~np.isnan(X["ya_c"][:, 1])
print(f"== {series} {which}: windows with data {have.sum()} | strategy: limit BUY both YES and NO at L, minutes 1..14, hold to settlement")
print(f"{'L':>5} {'model':>6} {'P(yes fill)':>11} {'P(no fill)':>10} {'P(both)':>8} {'EV/contract-fill c':>18} {'EV per window (1 contract/side) c':>34} {'SD/window':>9}")
for L in [0.10, 0.20, 0.30, 0.37, 0.45]:
    for model in ["taker", "maker"]:
        if model == "taker":
            fy = np.nanmin(X["ya_l"][:, 1:15], axis=1) <= L + 1e-9
            fn = np.nanmax(X["yb_h"][:, 1:15], axis=1) >= 1 - L - 1e-9
            fee = fee_per_contract(L)
        else:
            # conservative maker: market traded/offered strictly through L
            fy = (np.nanmin(X["ya_l"][:, 1:15], axis=1) < L - 1e-9) | (np.nanmin(X["p_l"][:, 1:15], axis=1) < L - 1e-9)
            fn = (np.nanmax(X["yb_h"][:, 1:15], axis=1) > 1 - L + 1e-9) | (np.nanmax(X["p_h"][:, 1:15], axis=1) > 1 - L + 1e-9)
            fee = 0.0
        fy &= have; fn &= have
        pnl = np.where(fy, y - L - fee, 0) + np.where(fn, (1 - y) - L - fee, 0)
        nf = fy.sum() + fn.sum()
        ev_fill = pnl[have].sum() / max(nf, 1)
        print(f"{L:5.2f} {model:>6} {fy[have].mean():11.3f} {fn[have].mean():10.3f} {(fy&fn)[have].mean():8.3f} {ev_fill*100:18.2f} {pnl[have].mean()*100:34.3f} {pnl[have].std()*100:9.1f}")

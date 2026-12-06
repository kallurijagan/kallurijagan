import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spot import *
which = tuple(sys.argv[1].split(",")) if len(sys.argv) > 1 else ("live",)
m, c = load("KXBTC15M", which); X = to_matrix(m, c); y = m["y"].values.astype(float)
cb = load_cb()
spot, sig, cbavg = spot_features(m, cb)
S = m["strike"].values
basis = S - cbavg
print("markets", len(m), "basis strike-coinbase: median", np.nanmedian(basis).round(2), "IQR", np.nanpercentile(basis, [25, 75]).round(2), "abs>50:", np.nanmean(np.abs(basis) > 50).round(3))
print("sigma 1m median", np.nanmedian(sig))
ok_all = ~np.isnan(S) & ~np.isnan(sig) & (np.abs(basis) < 50)
print(f"{'k':>3} {'n':>6} {'Brier mkt':>10} {'Brier mdl':>10} {'corr(mdl-mid)':>13} | edge-trades: thr, n, EV c/contract after fee")
for k in [3, 5, 8, 10, 12, 13, 14]:
    ya = X["ya_c"][:, k]; yb = X["yb_c"][:, k]; mid = (ya + yb) / 2
    # adjust spot by basis estimate (median) so that model is on BRTI scale
    pm = model_prob(spot[:, k] + np.nanmedian(basis), S, sig, k)
    ok = ok_all & ~np.isnan(ya) & ~np.isnan(yb) & ~np.isnan(pm) & (ya < 1) & (yb > 0)
    b_mkt = np.mean((mid[ok] - y[ok])**2); b_mdl = np.mean((pm[ok] - y[ok])**2)
    line = f"{k:3d} {ok.sum():6d} {b_mkt:10.5f} {b_mdl:10.5f} {np.corrcoef(pm[ok]-mid[ok], y[ok]-mid[ok])[0,1]:13.3f} |"
    for thr in [0.03, 0.06, 0.10]:
        buy_yes = ok & (pm - ya > thr); buy_no = ok & ((1 - pm) - (1 - yb) > thr)
        ev = np.concatenate([(y - ya - fee_per_contract(ya))[buy_yes], ((1 - y) - (1 - yb) - fee_per_contract(1 - yb))[buy_no]])
        line += f" {thr:.2f}:{len(ev):5d} {100*ev.mean() if len(ev) else float('nan'):6.2f} |"
    print(line)

import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fav import *
pd.set_option("display.width", 250)
for series, rule in [("KXGOLD15M", (5, 12, 0.95, 0.99)), ("KXBTC15M", (5, 8, 0.95, 0.97))]:
    m, c = load(series, ("live", "hist")); X = to_matrix(m, c)
    have = ~np.isnan(X["ya_c"][:, 5]); m = m[have].reset_index(drop=True); X = {k: v[have] for k, v in X.items()}
    k1, k2, a, b = rule
    t = fav_trades(m, X, k1, k2, a, b)
    print(f"===== {series} rule minutes {k1}-{k2} ask {a}-{b}: trades {len(t)}")
    # 1) slippage sensitivity (per contract EV, cents)
    for slip in [0, 0.001, 0.002, 0.003, 0.005]:
        p = t["price"] + slip
        ev = (t["win"] - p - fee_per_contract(p)).mean() * 100
        print(f"   slippage {slip*100:.1f}c -> EV {ev:+.3f} c/contract")
    # 2) stop-loss: sell at the bid if the favourite's bid falls below S (taker fee on exit)
    idx = t.index.values; side = t["side"].values; kin = t["k"].values; price = t["price"].values; win = t["win"].values
    for S in [0.80, 0.70, 0.50]:
        pnl = []
        for j in range(len(t)):
            i = idx[j]; exited = False
            for k in range(kin[j] + 1, 15):
                yb, ya = X["yb_c"][i, k], X["ya_c"][i, k]
                if np.isnan(yb) or np.isnan(ya): continue
                bid = yb if side[j] == 1 else 1 - ya   # what we can sell our side for
                if bid < S:
                    pnl.append(bid - price[j] - fee_per_contract(price[j]) - fee_per_contract(bid)); exited = True; break
            if not exited:
                pnl.append(win[j] - price[j] - fee_per_contract(price[j]))
        pnl = np.array(pnl)
        print(f"   stop-loss at bid<{S:.2f}: EV {pnl.mean()*100:+.3f} c/contract, worst {pnl.min()*100:.0f}c, share stopped {np.mean(pnl > -0.5)*0 + np.mean([1 for _ in []]) if False else ''}")
    # 3) maker variant: at first minute when favourite BID in [a-0.01, b-0.01], rest a bid at that price; filled if ask later trades below it
    entered = np.zeros(len(m), bool); res = []
    y = m["y"].values
    for k in range(k1, k2 + 1):
        ya = X["ya_c"][:, k]; yb = X["yb_c"][:, k]
        yes_fav = ya >= (1 - yb)
        bid = np.where(yes_fav, yb, 1 - ya)
        cond = ~entered & ~np.isnan(ya) & ~np.isnan(yb) & (bid >= a - 0.01) & (bid <= b - 0.01)
        for i in np.where(cond)[0]:
            # filled if in a later minute our side's ask goes strictly below our bid (someone sold to us)
            filled = False
            for kk in range(k + 1, 15):
                lo = X["ya_l"][i, kk] if yes_fav[i] else 1 - X["yb_h"][i, kk]
                if not np.isnan(lo) and lo < bid[i] - 1e-9: filled = True; break
            w = y[i] if yes_fav[i] else 1 - y[i]
            res.append((filled, w, bid[i]))
        entered |= cond
    r = np.array(res, dtype=float)
    f = r[:, 0] == 1
    print(f"   MAKER variant: orders {len(r)}, fill rate {f.mean():.3f}, win% when filled {100*r[f,1].mean():.2f}, EV per filled contract {100*(r[f,1]-r[f,2]).mean():+.3f}c (no fee)")
    # 4) hour of day (America/New_York) of losses vs trades
    hr = t["open_ts"].dt.tz_convert("America/New_York").dt.hour
    g = t.groupby(hr).agg(trades=("win","size"), win=("win","mean"), ev=("pnl1","mean"))
    g["ev"] *= 100; g["win"] *= 100
    print("   by NY hour (trades, win%, EV c):", " ".join(f"{h}:{int(r_.trades)}/{r_.win:.1f}/{r_.ev:+.1f}" for h, r_ in g.iterrows()))

import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fav import *
pd.set_option("display.width", 250)
series = sys.argv[1]; k1, k2, a, b = int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
m, c = load(series, ("live", "hist")); X = to_matrix(m, c)
have = ~np.isnan(X["ya_c"][:, 5]); m = m[have].reset_index(drop=True); X = {k: v[have] for k, v in X.items()}
t = fav_trades(m, X, k1, k2, a, b)
t["month"] = t["open_ts"].dt.strftime("%Y-%m")
nw = m.groupby(m["open_ts"].dt.strftime("%Y-%m")).size()
g = t.groupby("month").agg(trades=("pnl","size"), win=("win","mean"), price=("price","mean"), ev_c=("pnl1","mean"), pnl=("pnl","sum"), losses=("win", lambda s: (1-s).sum()))
g["windows"] = nw; g["per_window$"] = g["pnl"] / g["windows"]; g["ev_c"] *= 100; g["win"] *= 100
print(f"== {series} rule: minutes {k1}-{k2}, favourite ask {a}-{b}, size so a win nets ~$1")
print(g.round(3).to_string())
print("TOTAL trades", len(t), "win%", round(100*t["win"].mean(),2), "EV c/contract", round(100*t["pnl1"].mean(),3), "total $", round(t["pnl"].sum(),1), "per window $", round(t["pnl"].sum()/len(m),3))

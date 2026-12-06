import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from load import *
pd.set_option("display.width", 250)
series = sys.argv[1]; which = tuple(sys.argv[2].split(",")) if len(sys.argv) > 2 else ("live",)
m, c = load(series, which)
X = to_matrix(m, c); y = m["y"].values
bins = [0, .03, .10, .25, .40, .60, .75, .90, .95, .97, .99, 1.0]
evs, zs, ns = {}, {}, {}
for k in range(1, 15):
    ya = X["ya_c"][:, k]; yb = X["yb_c"][:, k]
    p = np.concatenate([ya, 1 - yb]); w = np.concatenate([y, 1 - y]).astype(float)
    ok = ~np.isnan(p) & (p > 0.001) & (p < 0.999)
    p, w = p[ok], w[ok]
    df = pd.DataFrame({"b": pd.cut(p, bins), "p": p, "w": w, "fee": fee_per_contract(p)})
    g = df.groupby("b", observed=False).agg(n=("w","size"), price=("p","mean"), win=("w","mean"), fee=("fee","mean"))
    ev = (g["win"] - g["price"] - g["fee"]) * 100
    se = np.sqrt(np.clip(g["win"]*(1-g["win"]), 0.0025*(1-0.0025), None) / g["n"]) * 100
    evs[k] = ev.round(2); zs[k] = (ev / se).round(1); ns[k] = g["n"]
print(f"== {series} {which} markets={len(m)} | NET EV (cents/contract) of buying a side at its ask at end of minute k, by price bucket")
print(pd.DataFrame(evs).to_string())
print("-- z-scores")
print(pd.DataFrame(zs).to_string())
print("-- counts")
print(pd.DataFrame(ns).to_string())

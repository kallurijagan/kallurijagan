import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from load import *
pd.set_option("display.width", 200)
series = sys.argv[1]; which = tuple(sys.argv[2].split(",")) if len(sys.argv) > 2 else ("live",)
m, c = load(series, which)
X = to_matrix(m, c)
y = m["y"].values
bins = [0, .05, .10, .20, .30, .40, .50, .60, .70, .80, .85, .90, .93, .95, .97, .98, .99, 1.0]
print(f"===== {series} {which} n={len(m)}  (buy side at ASK at end of minute k; EV in cents per $1 contract)")
for k in [1, 3, 5, 8, 10, 11, 12, 13, 14]:
    ya = X["ya_c"][:, k]; yb = X["yb_c"][:, k]
    # side YES: price = ya, win = y ; side NO: price = 1-yb, win = 1-y
    p = np.concatenate([ya, 1 - yb]); w = np.concatenate([y, 1 - y]).astype(float)
    ok = ~np.isnan(p) & (p > 0.001) & (p < 0.999)
    p, w = p[ok], w[ok]
    b = pd.cut(p, bins)
    df = pd.DataFrame({"b": b, "p": p, "w": w, "fee": fee_per_contract(p)})
    g = df.groupby("b", observed=True).agg(n=("w","size"), price=("p","mean"), win=("w","mean"), fee=("fee","mean"))
    g["ev_gross"] = (g["win"] - g["price"]) * 100
    g["se"] = np.sqrt(g["win"] * (1 - g["win"]) / g["n"]) * 100
    g["ev_net"] = g["ev_gross"] - g["fee"] * 100
    g["z_net"] = g["ev_net"] / g["se"].replace(0, np.nan)
    print(f"--- k={k} (time left {15-k} min)")
    print(g[["n","price","win","ev_gross","fee","ev_net","se","z_net"]].round(3).to_string())

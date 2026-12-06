import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fav import *
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
for series in ["KXBTC15M", "KXGOLD15M"]:
    m, c = load(series, ("live",)); X = to_matrix(m, c)
    rows = []
    for (k1, k2) in [(5, 8), (6, 10), (8, 11), (10, 12), (12, 14)]:
        for (a, b) in [(0.90, 0.95), (0.95, 0.97), (0.97, 0.99), (0.95, 0.99), (0.90, 0.99)]:
            t = fav_trades(m, X, k1, k2, a, b)
            s = summarize(t, len(m), f"k{k1}-{k2} {a:.2f}-{b:.2f}")
            rows.append(s)
    print("=====", series, "live (Oct 7 - Dec 6)")
    print(pd.DataFrame(rows).to_string(index=False))

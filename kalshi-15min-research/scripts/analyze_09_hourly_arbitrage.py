import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from load import *
pairs = pd.DataFrame(json.load(open(f"{D}/hourly_pairs.json")))
hc = pd.read_csv(f"{D}/candles_hourly_pairs.csv")
qc = pd.concat([pd.read_csv(f"{D}/candles_KXBTC15M.csv")] + [pd.read_csv(f) for f in glob.glob(f"{D}/candles_hist_KXBTC15M*.csv")]).drop_duplicates(["ticker","k"])
def piv(df, col):
    return df.pivot_table(index="ticker", columns="k", values=col, aggfunc="last")
H = {col: piv(hc, col) for col in ["ya_c","yb_c","ya_l","yb_h"]}
Q = {col: piv(qc[qc["ticker"].isin(pairs["q"])], col) for col in ["ya_c","yb_c","ya_l","yb_h"]}
rows = []
for _, p in pairs.iterrows():
    for k in range(1, 15):
        def gv(D_, t, col):
            try: return D_[col].at[t, k]
            except KeyError: return np.nan
        b15, a15 = gv(Q, p["q"], "yb_c"), gv(Q, p["q"], "ya_c")
        alo = gv(H, p["lo"], "ya_c") if p["lo"] else np.nan
        bhi = gv(H, p["hi"], "yb_c") if p["hi"] else np.nan
        rows.append((p["q"], k, b15, a15, alo, bhi))
R = pd.DataFrame(rows, columns=["q","k","bid15","ask15","ask_lo","bid_hi"])
R["gapA"] = R["bid15"] - R["ask_lo"]          # buy lo-YES + buy 15m-NO  (cost 1 - gapA)
R["gapB"] = R["bid_hi"] - R["ask15"]          # buy 15m-YES + buy hi-NO  (cost 1 - gapB)
R["feeA"] = fee_per_contract(R["ask_lo"]) + fee_per_contract(1 - R["bid15"])
R["feeB"] = fee_per_contract(R["ask15"]) + fee_per_contract(1 - R["bid_hi"])
R["netA"] = R["gapA"] - R["feeA"]; R["netB"] = R["gapB"] - R["feeB"]
okA = R[["bid15","ask_lo"]].notna().all(axis=1) & (R["ask_lo"] < 1) & (R["bid15"] > 0)
okB = R[["ask15","bid_hi"]].notna().all(axis=1) & (R["ask15"] < 1) & (R["bid_hi"] > 0)
print("15m windows paired with hourly markets:", pairs["q"].nunique(), " minute-observations A:", okA.sum(), " B:", okB.sum())
for name, ok, gap, net in [("A (15m UP priced ABOVE the lower hourly strike)", okA, "gapA", "netA"), ("B (upper hourly strike priced ABOVE 15m UP)", okB, "gapB", "netB")]:
    g = R.loc[ok, gap]; n = R.loc[ok, net]
    print(f"-- {name}")
    print(f"   gap>0: {(g>0).mean()*100:.2f}% of minute-snapshots | gap>0 after fees: {(n>0).mean()*100:.2f}% | windows with any net>0: {R.loc[ok & (R[net]>0),'q'].nunique()}")
    if (n > 0).any():
        print("   net profit per $1 pair when positive (cents): median", round(100*n[n>0].median(),2), "mean", round(100*n[n>0].mean(),2), "max", round(100*n[n>0].max(),2))
        print("   by minute k:", R.loc[ok & (R[net]>0)].groupby("k").size().to_dict())
    print("   gap percentiles (cents):", np.round(100*np.nanpercentile(g, [50, 90, 99, 99.9]), 2))

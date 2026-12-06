import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from load import *
from math import erf, sqrt
def Phi(x): return 0.5 * (1 + np.vectorize(erf)(x / sqrt(2)))
def load_cb():
    cb = pd.read_csv(f"{D}/coinbase_btcusd_1m.csv", header=None, names=["t","low","high","open","close","vol"])
    cb = cb.drop_duplicates("t").sort_values("t").set_index("t")
    full = np.arange(cb.index.min(), cb.index.max() + 60, 60)
    cb = cb.reindex(full)
    cb["close"] = cb["close"].ffill(); 
    for col in ["open","high","low"]: cb[col] = cb[col].fillna(cb["close"])
    cb["lr"] = np.log(cb["close"]).diff()
    return cb
def spot_features(m, cb, kmax=15, vol_win=60):
    """spot[k] = Coinbase close at end of minute k (k=0 -> at open). sigma = stdev of 1m log returns over the prior vol_win minutes."""
    t0 = ((m["open_ts"] - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta("1s")).values.astype(np.int64)
    idx = cb.index.values; close = cb["close"].values
    pos0 = np.searchsorted(idx, t0)  # candle starting at t0 -> its close is end of minute 1
    n = len(m); spot = np.full((n, kmax + 1), np.nan)
    for k in range(0, kmax + 1):
        p = pos0 + k - 1  # candle starting at t0+(k-1)min closes at t0+k min
        ok = (p >= 0) & (p < len(idx))
        spot[ok, k] = close[p[ok]]
    lr = cb["lr"].values
    roll = pd.Series(lr).rolling(vol_win, min_periods=vol_win // 2).std().values
    sig = np.full(n, np.nan); okp = (pos0 - 1 >= 0) & (pos0 - 1 < len(idx))
    sig[okp] = roll[pos0[okp] - 1]
    # basis: Coinbase avg over the minute before open vs strike
    pb = pos0 - 1; okb = (pb >= 0) & (pb < len(idx))
    cbavg = np.full(n, np.nan)
    cbavg[okb] = (cb["open"].values[pb[okb]] + cb["high"].values[pb[okb]] + cb["low"].values[pb[okb]] + cb["close"].values[pb[okb]]) / 4
    return spot, sig, cbavg
def model_prob(spot_k, strike, sig, k, total=15):
    rem = total - k  # minutes remaining
    # final value = avg over last minute -> effective variance (rem-1) + 1/3 minutes (rem>=1)
    veff = np.maximum(rem - 1, 0) + 1/3 if rem >= 1 else 1e-6
    z = np.log(spot_k / strike) / (sig * np.sqrt(veff))
    return Phi(z)

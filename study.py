"""Pick windows on 1991-2007, score 2008-2026 once. Writes data/results.json."""
import json, numpy as np, pandas as pd, gs_quant.timeseries as ts
from hedge import *
WINDOWS, TRAIN, TEST = (21, 63, 126, 252), slice("1991-01-01", "2007-12-31"), slice("2008-01-01", "2026-12-24")

def tail(x): return float(x[x <= x.quantile(0.01)].mean())
def ratio_range(a, b, block=21, reps=2000, seed=7):
    """95% range of std(a)/std(b), resampling whole blocks of days."""
    rng, n = np.random.default_rng(seed), len(a); starts = rng.integers(0, n - block + 1, (reps, n // block + 1))
    idx = (starts[:, :, None] + np.arange(block)).reshape(reps, -1)[:, :n]; q = a.values[idx].std(1) / b.values[idx].std(1)
    return [float(a.std() / b.std()), *map(float, np.percentile(q, [2.5, 97.5]))]

def main():
    y = load(); r = bond_returns(y); reg = {"one": regression_one, "two": regression_two}
    common = r[TRAIN].index[r[TRAIN].index >= r.index[260]]  # every window is judged on the same days
    tune = {k: {w: float(pnl(r, f(r, w)).reindex(common).std()) for w in WINDOWS} for k, f in reg.items()}
    best = {k: min(v, key=v.get) for k, v in tune.items()}
    ratios = {"none": None, "duration10": duration_one(y), "regression10": regression_one(r, best["one"]), "duration2_10": duration_two(y), "regression2_10": regression_two(r, best["two"])}
    P = {k: pnl(r, h)[TEST] for k, h in ratios.items()}; days = P["none"].index; assert all(p.index.equals(days) for p in P.values())
    out = {"windows": best, "tuning": tune, "test_days": len(days), "first": str(days[0].date()), "last": str(days[-1].date()), "hedges": {}, "years": {}}
    for k, p in P.items():
        h = ratios[k]; trade = 0 if h is None else float((h.diff().abs().sum(axis=1)[TEST]).mean() * 252 * NOTIONAL)
        out["hedges"][k] = {"daily_std": float(p.std()), "removed": float(1 - p.var() / P["none"].var()), "worst1pct": tail(p), "worst_day": float(p.min()), "worst_date": str(p.idxmin().date()), "traded_per_year": trade}
    out["regression_vs_duration_10"] = ratio_range(P["regression10"], P["duration10"])
    out["regression_vs_duration_2_10"] = ratio_range(P["regression2_10"], P["duration2_10"])
    out["years"] = {k: {int(a): float(v) for a, v in p.groupby(p.index.year).std().items()} for k, p in P.items()}
    m = lambda s: [[str(d.date())[:7], round(float(v), 4)] for d, v in s.resample("ME").last().dropna().items()]
    full = {k: ratios[k] for k in ("duration10", "regression10")}
    out["ratio10"] = {k: m(h.y10["1991":]) for k, h in full.items()}
    out["corr"] = m(ts.correlation(r.y5, r.y10, Window(252, 252), type_=ts.SeriesType.RETURNS)["1991":])
    out["yields"] = y.iloc[-1].to_dict(); out["yields_date"] = str(y.index[-1].date()); out["last_ratios"] = {k: h.iloc[-1].to_dict() for k, h in ratios.items() if h is not None}
    # A few real days for the page: yields the evening before and that evening, and the hedges held overnight.
    out["days"] = {}
    for d in ("2008-12-17", "2011-08-09", "2020-03-18", "2022-06-13", "2023-03-13"):
        i = y.index.get_loc(d); e = y.index[i - 1]
        out["days"][d] = {"before": y.loc[e].to_dict(), "after": y.loc[d].to_dict(), "ratios": {k: h.loc[e].to_dict() for k, h in ratios.items() if h is not None}, "pnl": {k: float(p[d]) for k, p in P.items()}}
    json.dump(out, open("data/results.json", "w"), indent=1); return out

if __name__ == "__main__":
    o = main(); print("windows", o["windows"], {k: {a: round(b) for a, b in v.items()} for k, v in o["tuning"].items()})
    for k, h in o["hedges"].items(): print(f"{k:15} std ${h['daily_std']:>8,.0f}  removed {h['removed']:.1%}  worst 1% ${h['worst1pct']:>9,.0f}  worst ${h['worst_day']:>9,.0f} {h['worst_date']}  trades ${h['traded_per_year']/1e6:.0f}M/yr")
    print("10y  regression/duration", [round(x, 3) for x in o["regression_vs_duration_10"]]); print("2+10 regression/duration", [round(x, 3) for x in o["regression_vs_duration_2_10"]])

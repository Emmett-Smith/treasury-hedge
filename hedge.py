"""Hedging a 5-year Treasury note. The statistics come from gs-quant's offline functions."""
import warnings; warnings.filterwarnings("ignore", category=SyntaxWarning)
import numpy as np, pandas as pd
import gs_quant.timeseries as ts
from gs_quant.timeseries import Window

NOTIONAL = 10_000_000
YEARS = {"y2": 2, "y5": 5, "y10": 10}

# ---------- bond math ----------
def price(coupon, y, years):
    """Price per 100 of a bond paying `coupon` percent a year in two halves, at yield `y` percent."""
    n, c, r = years * 2, coupon / 2, np.asarray(y, float) / 200
    with np.errstate(divide="ignore", invalid="ignore"):
        p = c * (1 - (1 + r) ** -n) / r + 100 * (1 + r) ** -n
    return np.where(np.abs(r) < 1e-12, c * n + 100, p)

def dv01(y, years):
    """Dollars lost per $100 of a par bond when its yield rises by 0.01 points."""
    return (price(y, y - 0.005, years) - price(y, y + 0.005, years))

def load(path="data/yields.csv"):
    return pd.read_csv(path, index_col="date", parse_dates=True)

def bond_returns(yields):
    """Daily return of a fresh par bond bought yesterday and repriced today. Interest is left out: it barely moves daily risk."""
    prev = yields.shift(1)
    return pd.DataFrame({k: price(prev[k], yields[k], n) / 100 - 1 for k, n in YEARS.items()}, index=yields.index).iloc[1:]

# ---------- hedge ratios: dollars of each hedge bond to short per dollar of 5-year ----------
def duration_one(yields):
    return pd.DataFrame({"y10": dv01(yields.y5, 5) / dv01(yields.y10, 10)}, index=yields.index)

def duration_two(yields):
    d5 = dv01(yields.y5, 5)
    return pd.DataFrame({"y2": 0.5 * d5 / dv01(yields.y2, 2), "y10": 0.5 * d5 / dv01(yields.y10, 10)}, index=yields.index)

def regression_one(r, window):
    return pd.DataFrame({"y10": ts.beta(r.y5, r.y10, Window(window, window), prices=False)})

def regression_two(r, window):
    """Two-variable least squares, solved from gs-quant's rolling variances and covariances."""
    w = Window(window, window)
    v2, v10, c = ts.var(r.y2, w), ts.var(r.y10, w), ts.cov(r.y2, r.y10, w)
    a, b, det = ts.cov(r.y5, r.y2, w), ts.cov(r.y5, r.y10, w), v2 * v10 - c * c
    return pd.DataFrame({"y2": (a * v10 - b * c) / det, "y10": (b * v2 - a * c) / det})

def pnl(r, ratios=None):
    """Daily dollars on $10 million of 5-year notes. Yesterday's ratio earns today's return."""
    own = r.y5 * NOTIONAL
    if ratios is None: return own
    held = ratios.shift(1).reindex(r.index)
    return (own - (held * r[held.columns] * NOTIONAL).sum(axis=1, skipna=False)).dropna()

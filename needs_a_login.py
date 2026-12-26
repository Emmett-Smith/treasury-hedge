"""Try a few parts of gs-quant with no Goldman client login and print what happens."""
import warnings; warnings.filterwarnings("ignore")
import datetime as dt, pandas as pd
import gs_quant.timeseries as ts
from gs_quant.instrument import IRSwap
from gs_quant.data import Dataset

def attempt(name, f):
    try: f(); print(f"works        {name}")
    except Exception as e: print(f"needs login  {name}: {type(e).__name__}: {str(e)[:90]}")

s = pd.Series(range(100, 160), index=pd.bdate_range("2024-01-01", periods=60), dtype=float)
attempt("statistics on your own data (volatility)", lambda: ts.volatility(s, 22))
attempt("describing a 10-year swap", lambda: IRSwap("Pay", "10y", "USD"))
attempt("pricing that swap", lambda: IRSwap("Pay", "10y", "USD").price())
attempt("Goldman's datasets", lambda: Dataset("FXIMPLIEDVOL").get_data(dt.date(2024, 1, 2), dt.date(2024, 1, 5)))

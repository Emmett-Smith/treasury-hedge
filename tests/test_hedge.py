import numpy as np, pandas as pd, pytest, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
from hedge import *

def fake(n=400, seed=1):
    g = np.random.default_rng(seed); s = np.cumsum(g.normal(0, .05, (n, 3)) @ np.array([[1, .8, .6], [0, .4, .5], [0, 0, .2]]), axis=0) + 4
    return pd.DataFrame(np.clip(s, .5, 12), columns=["y2", "y5", "y10"], index=pd.bdate_range("2000-01-03", periods=n))

def test_par_bond_costs_100():
    for y in (0.1, 4, 12): assert price(y, y, 10) == pytest.approx(100)
def test_price_matches_adding_up_the_payments():
    c, y, n = 5, 3.7, 10; assert price(c, y, 5) == pytest.approx(sum(2.5 / (1 + y / 200) ** k for k in range(1, n + 1)) + 100 / (1 + y / 200) ** n)
def test_zero_yield(): assert price(3, 0.0, 2) == pytest.approx(106)
def test_dv01_against_the_textbook_formula():
    y = 4.0; n = 20; r = y / 200; mod = (1 - (1 + r) ** -n) / (y / 100); assert dv01(y, 10) == pytest.approx(mod * 0.01, rel=1e-5)
def test_beta_matches_least_squares_by_hand():
    r = bond_returns(fake()); b = regression_one(r, 63).y10; x, y = r.y10.iloc[-63:], r.y5.iloc[-63:]
    assert b.iloc[-1] == pytest.approx(np.polyfit(x, y, 1)[0])
def test_two_bond_regression_matches_least_squares_by_hand():
    r = bond_returns(fake()); h = regression_two(r, 63).iloc[-1]; q = r.iloc[-63:]
    c = np.linalg.lstsq(np.c_[np.ones(63), q.y2, q.y10], q.y5, rcond=None)[0]; assert [h.y2, h.y10] == pytest.approx(c[1:])
def test_no_peeking():  # changing the last day's yields must not change any earlier hedge or P&L
    y = fake(); z = y.copy(); z.iloc[-1] += 1
    for f in (lambda y: duration_one(y), lambda y: duration_two(y), lambda y: regression_one(bond_returns(y), 63), lambda y: regression_two(bond_returns(y), 63)):
        a, b = pnl(bond_returns(y), f(y)), pnl(bond_returns(z), f(z)); pd.testing.assert_series_equal(a.iloc[:-1], b.iloc[:-1]); 
        pd.testing.assert_frame_equal(f(y).iloc[:-1], f(z).iloc[:-1])
def test_todays_pnl_uses_yesterdays_hedge():
    y = fake(); r = bond_returns(y); h = duration_one(y); t = r.index[100]; before = y.index[y.index.get_loc(t) - 1]
    assert pnl(r, h)[t] == pytest.approx(NOTIONAL * (r.y5[t] - h.y10[before] * r.y10[t]))
def test_duration_hedges_cancel_a_small_parallel_move():
    y = pd.DataFrame({"y2": [4, 4.01], "y5": [4.2, 4.21], "y10": [4.5, 4.51]}, index=pd.bdate_range("2020-01-01", periods=2)); r = bond_returns(y)
    for f in (duration_one, duration_two): assert abs(pnl(r, f(y)).iloc[0]) < 0.005 * abs(pnl(r).iloc[0])
def test_real_data_is_sane():
    y = load(); assert y.index.is_monotonic_increasing and y.index.is_unique and len(y) > 9000 and y.notna().all().all() and y.min().min() > 0 and y.max().max() < 10
    assert y.index.to_series().diff().dt.days.max() <= 7

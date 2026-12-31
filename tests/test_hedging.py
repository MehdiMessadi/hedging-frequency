import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / "first_study")]
from hedging import RULES, hedge, skew_delta, trades, variance_ratio  # noqa: E402
from pricing import DAYS, YEAR, straddle, vol_slope  # noqa: E402

RNG = np.random.default_rng(0)


def paths(n, vol, phi=0.0):
    e = RNG.normal(0, vol / math.sqrt(YEAR), (n, DAYS))
    for i in range(1, DAYS):
        e[:, i] += phi * e[:, i - 1]
    return np.c_[np.ones(n), np.exp(np.cumsum(e - vol**2 / 2 / YEAR, axis=1))]


def test_straddle_against_known_values():
    p, d, g = straddle(np.array([1.0]), 0.2, 1.0)
    assert abs(p[0] - 2 * 0.0796557) < 1e-6 and abs(d[0] - 0.0796557) < 1e-6
    up, dn = (straddle(np.array([x]), 0.2, 1.0) for x in (1.0001, 0.9999))
    assert abs((up[1][0] - dn[1][0]) / 0.0002 - g[0]) < 1e-3


def test_random_market_gives_no_edge_to_any_rule():
    x = paths(200000, 0.2)
    for r in RULES.values():
        pnl = hedge(x, np.full(len(x), 0.2), np.full(len(x), 4000.0), r, 0.0)[0]
        assert abs(pnl.mean()) < 4 * pnl.std() / math.sqrt(len(x))


def test_risk_grows_when_hedging_less():
    x = paths(20000, 0.2)
    s = [hedge(x, np.full(len(x), 0.2), np.full(len(x), 4000.0), k, 0.0)[0].std() for k in (1, 2, 5, 10, 10**6)]
    assert s == sorted(s)


def test_zigzag_rewards_waiting_and_trend_punishes_it():
    for phi, sign in ((-0.15, 1), (0.15, -1)):
        x = paths(50000, 0.2, phi)
        v, l = np.full(len(x), 0.2), np.full(len(x), 4000.0)
        assert sign * (hedge(x, v, l, 5, 0.0)[0].mean() - hedge(x, v, l, 1, 0.0)[0].mean()) > 1
        assert sign * (1 - variance_ratio(pd.Series(np.diff(np.log(x), axis=1).ravel()), 5)) > 0


def test_costs_and_trade_dates():
    x = np.ones((1, DAYS + 1))
    x[:, 1:] = 1.05
    a, b = (hedge(x, np.array([0.2]), np.array([100.0]), 1, c)[0][0] for c in (0.0, 1.0))
    assert b < a
    s = pd.Series(np.arange(1.0, 101), pd.bdate_range("2000-01-03", periods=100))
    p, v, level, dates = trades(s, pd.Series(0.2, s.index))
    assert level[10] == 11 and p[10, -1] == 32 / 11 and dates[10] == s.index[10]


def test_delta_with_constant_daily_vol_is_the_base_case():
    x = paths(500, 0.2)
    v, l = np.full(500, 0.2), np.full(500, 4000.0)
    for rule in RULES.values():
        assert np.allclose(hedge(x, v, l, rule)[0], hedge(x, v, l, rule, daily_vol=np.full(x.shape, 0.2))[0])


def linked_market(n=6000, slope=-1.0):
    r = RNG.normal(0, 0.01, n)
    v = np.empty(n)
    v[0] = 0.16
    for i in range(1, n):
        v[i] = max(v[i - 1] + slope * r[i] + 0.05 * (0.16 - v[i - 1]), 0.08)
    i = pd.bdate_range("1990-01-01", periods=n)
    return pd.Series(1000 * np.exp(np.cumsum(r)), i), pd.Series(v, i)


def test_correction_finds_the_slope_and_cuts_daily_risk():
    p, v = linked_market()
    assert abs(vol_slope(p, v).iloc[-1] + 1) < 0.15
    assert skew_delta(p, v, 1.0)[0].to_numpy().std() < 0.97 * skew_delta(p, v, 0.0)[0].to_numpy().std()


def test_daily_marks_add_up_to_the_result_at_expiry():
    p, v = linked_market(1500)
    v[:] = 0.16
    _, e = skew_delta(p, v + 1e-12 * np.arange(1500), 0.0)
    x, vol, level, d = trades(p, v)
    assert np.allclose(e, pd.Series(hedge(x, vol, level, 1)[0], d).loc[e.index], atol=1e-5)


def test_slope_uses_the_past_only():
    p, v = linked_market(2000)
    p2, v2 = p.copy(), v.copy()
    p2.iloc[1500:] *= 2
    v2.iloc[1500:] *= 3
    assert np.allclose(vol_slope(p, v).iloc[600:1500], vol_slope(p2, v2).iloc[600:1500])

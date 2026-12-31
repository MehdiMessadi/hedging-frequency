"""No download needed: everything runs on simulated markets where the right answer is known."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / "first_study")]
from hedging import hedge, trades  # noqa: E402
from pricing import DAYS, YEAR, interval, straddle, vol_slope  # noqa: E402
from robustness import SHARE, compare, put_price, risk_ratio  # noqa: E402

DATES = pd.bdate_range("1950-01-02", periods=20000)


def random_market(n=20000, vol=0.16, seed=1, echo=0.0):
    """Price with constant vol. echo: part of each day's move repeated the next day (negative: it zigzags)."""
    z = np.random.default_rng(seed).standard_normal(n) * vol / YEAR**0.5
    for i in range(1, n):
        z[i] += echo * z[i - 1]
    price = pd.Series(1000 * np.exp(np.cumsum(z - vol**2 / 2 / YEAR)), DATES[:n])
    return price, pd.Series(vol, price.index)


def fear_market(n=20000, link=-0.8, seed=2):
    """Vol rises when the price falls. The vol index is the vol expected over the next 21 days."""
    back, mean, noise, dt = 4.0, 0.03, 0.45, 1 / YEAR
    v, x, out = mean, 0.0, []
    for z, w in np.random.default_rng(seed).standard_normal((n, 2)):
        out.append((x, v))
        a = max(v, 1e-4)
        x += -a / 2 * dt + (a * dt) ** 0.5 * z
        v = max(v + back * (mean - v) * dt + noise * (a * dt) ** 0.5 * (link * z + (1 - link**2) ** 0.5 * w), 1e-4)
    x, v = np.array(out).T
    k = (1 - np.exp(-back * DAYS * dt)) / (back * DAYS * dt)
    return pd.Series(1000 * np.exp(x), DATES[:n]), pd.Series(np.sqrt(mean + (v - mean) * k), DATES[:n])


def pnl(price, vol, rule):
    paths, v, level, _ = trades(price, vol)
    return hedge(paths, v, level, rule, 0.0)[0]


def daily_risk(price, vol, slope, share):
    return compare(price, vol, points=0.0, slope=slope, share=share)[1]["daily"].std()


def test_delta_and_vega_match_small_moves():
    s, vol, t, h = np.array([0.93, 1.0, 1.06]), 0.2, 15 / YEAR, 1e-3
    _, delta, gamma = straddle(s, vol, t)
    assert np.allclose((straddle(s + h, vol, t)[0] - straddle(s - h, vol, t)[0]) / (2 * h), delta, atol=1e-3)
    vega = gamma * s**2 * vol * t                                    # the identity used by the skew delta
    assert np.allclose((straddle(s, vol + h, t)[0] - straddle(s, vol - h, t)[0]) / (2 * h), vega, atol=1e-3)


def test_no_rule_has_an_edge_in_a_random_market():
    price, vol = random_market()
    for rule in (1, 5, "band"):
        lo, hi = interval(pnl(price, vol, rule))
        assert lo - 1 < 0 < hi + 1


def test_waiting_pays_when_it_zigzags_and_costs_when_it_trends():
    for echo, sign in ((-0.15, 1), (0.15, -1)):
        price, vol = random_market(echo=echo)
        assert sign * (pnl(price, vol, 5) - pnl(price, vol, 1)).mean() > 2


def test_skew_hedge_of_one_trade_by_hand():
    price, vol = fear_market(700)
    slope = vol_slope(price, vol)
    row, table = compare(price, vol, points=0.0, slope=slope, share=SHARE)
    day = table.index[-1]
    i = price.index.get_loc(day)
    s, v = (price.iloc[i : i + DAYS + 1] / price.iloc[i]).to_numpy(), vol.iloc[i]
    premium = float(straddle(1.0, v, DAYS / YEAR)[0])
    total = premium - abs(s[-1] - 1)
    for k in range(DAYS):
        t = (DAYS - k) / YEAR
        _, delta, gamma = (float(q) for q in straddle(s[k], v, t))
        total += (delta + SHARE * slope.iloc[i + k] * gamma * s[k] * v * t) * (s[k + 1] - s[k])
    assert np.isclose(100 * total / premium, table.daily.iloc[-1])


def test_skew_delta_lowers_risk_only_with_the_right_sign():
    price, vol = fear_market()
    slope = vol_slope(price, vol)
    assert slope.median() < -0.5
    flat = daily_risk(price, vol, slope, 0.0)
    assert daily_risk(price, vol, slope, SHARE) < flat < daily_risk(price, vol, slope, -SHARE)


def test_the_future_is_never_used():
    price, vol = fear_market(3000)
    cut = 2000
    changed = price.copy(), vol.copy()
    changed[0].iloc[cut:] *= 1.5
    changed[1].iloc[cut:] *= 2
    a, b = (compare(p, v, slope=vol_slope(p, v), share=1.0)[1] for p, v in ((price, vol), changed))
    end = price.index[cut - DAYS - 1]
    assert len(a[:end]) > 1000 and np.allclose(a[:end], b[:end])


def test_risk_ratio():
    a, b = np.random.default_rng(0).standard_normal((2, 8000))
    ratio, low, high = risk_ratio(1.2 * a, b)
    assert low < 1.2 < high < low + 0.15 and np.allclose(risk_ratio(a, a), 1)


def test_put_price():
    at_the_money = put_price(100, 100, 0.2, 21 / YEAR, 0.0, 0.0)
    assert np.isclose(2 * at_the_money / 100, straddle(1.0, 0.2, 21 / YEAR)[0], atol=1e-6)
    assert np.isclose(put_price(80, 100, 0.2, 1 / 365, 0.0, 0.0), 20, atol=1e-6)

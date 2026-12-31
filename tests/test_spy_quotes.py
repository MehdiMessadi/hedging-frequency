"""The study on tables, run on made-up files in the layout of the source, where vol, slope and results are known."""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / "first_study")]
import spy_quotes as s  # noqa: E402
from hedging import RULES, hedge, trades  # noqa: E402
from pricing import DAYS, YEAR, straddle  # noqa: E402
from real_quotes import play as play_one  # noqa: E402

RATE = 0.03


def chain(day, expiry, spot, vol, left, gap, wide):
    """Calls and puts of one expiry, in the columns of the source."""
    k = np.arange(round(spot / gap) - wide, round(spot / gap) + wide + 1) * gap
    n = (expiry - day).days
    f, df = spot * math.exp(RATE * n / 365), math.exp(-RATE * n / 365)
    mid = straddle(f / k, vol, max(left, 1e-6) / YEAR)[0] * k
    out = []
    for kind, m in (("call", (mid + f - k) / 2), ("put", (mid - f + k) / 2)):
        m = m * df
        out.append(pd.DataFrame({"date": f"{day:%Y-%m-%d}", "expiration": f"{expiry:%Y-%m-%d}", "strike": k, "type": kind, "bid": np.where(m < 0.005, 0, m - 0.005), "ask": np.where(m < 0.005, 0.01, m + 0.005)}))
    return pd.concat(out)


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    """Three years of index moves, the last one with options. When the index falls 1%, the vol of every option rises 0.8 point. Expiries are Saturdays."""
    rng, days = np.random.default_rng(5), pd.bdate_range("2019-01-01", "2021-12-31")
    r, v = rng.normal(0, 0.012, len(days)), np.full(len(days), 0.20)
    for i in range(1, len(days)):
        v[i] = np.clip(v[i - 1] - 0.8 * r[i] + 0.05 * (0.20 - v[i - 1]), 0.10, 0.60)
    spot, vol = pd.Series(400 * np.exp(np.cumsum(r)), days), pd.Series(v, days)
    old, home = (s.PRIVATE, s.load), tmp_path_factory.mktemp("quotes")
    (home / "spy").mkdir()
    use = days[days >= "2021-01-01"]
    rows = [chain(d, e, spot[d], vol[d], ((use > d) & (use <= e)).sum(), 5, 30) for d in use for e in pd.date_range(d, d + pd.Timedelta(days=42), freq="W-SAT")]
    pd.concat(rows).to_parquet(home / "spy" / "options_2021.parquet")
    pd.DataFrame({"date": days.strftime("%Y-%m-%d"), "close": spot.to_numpy()}).to_parquet(home / "spy" / "underlying_prices.parquet")
    series = {"SPX": spot, "VIX": 100 * vol / 0.85, "BILL": pd.Series(100 * RATE, days), "SPY dividends": pd.Series([], pd.DatetimeIndex([]), dtype=float)}
    s.PRIVATE, s.load = home, series.get
    yield spot, vol
    s.PRIVATE, s.load = old


@pytest.fixture(scope="module")
def sold(world):
    q, close, _, _ = s.read_fund("SPY", [2021])
    return q, close, *s.build(q, close, early=False)


def test_saturday_expiries_and_unknown_results(sold):
    q, close, k, T, _ = sold
    assert (k.expiry.dt.day_of_week == 5).all() and (k.end.dt.day_of_week == 4).all()
    assert k.expiry.max() <= close.index[-1]                             # no sale whose result is not known yet
    assert np.allclose(T["end"] * k.strike, close[k.end])


def test_zero_bids_are_kept(world):
    q = s.read_year("SPY", 2021)
    assert ((q.bid_c == 0) | (q.bid_p == 0)).mean() > 0.05 and (q.ask_c > q.bid_c).all()
    assert (q.expiry - q.day).dt.days.max() <= 35


def test_forward_and_vol_are_recovered(world, sold):
    spot, vol = world
    q, _, k, T, _ = sold
    assert np.allclose(q.forward, spot[q.day].to_numpy() * np.exp(RATE * (q.expiry - q.day).dt.days / 365), rtol=2e-4)
    assert np.allclose(T["iv"][:, 0], vol[k.sold], atol=2e-3)
    assert np.isnan(s.implied_vol(0.0, 1.0, 0.1)) and abs(s.implied_vol(straddle(np.array([1.02]), 0.23, 0.1)[0][0], 1.02, 0.1) - 0.23) < 1e-9


def quotes(rows):
    """Table of quotes from (day, expiry, strike, call, put), with a spread of 0.02."""
    q = pd.DataFrame(rows, columns=["day", "expiry", "strike", "c", "p"])
    return q[["day", "expiry", "strike"]].assign(bid_c=q.c - 0.01, ask_c=q.c + 0.01, bid_p=q.p - 0.01, ask_p=q.p + 0.01)


def test_price_is_read_at_the_time_of_the_quotes():
    """The fund gains 1% between its close and the quotes. A dividend of 2 lies ahead of the second expiry, and calls keep 40% of it. On the last day no expiry comes before the dividend."""
    days = pd.bdate_range("2021-02-15", "2021-03-19")
    close, true, dividends = pd.Series(100.0, days), 101.0, pd.Series([2.0], [days[-2]])
    rows = [(d, e, k, 5 + max(true - gone - k, 0), 5 + max(k - true + gone, 0)) for d, e, gone in ((days[0], days[9], 0.0), (days[0], days[-1], 2 * 0.6), (days[10], days[-1], 2 * 0.6)) for k in (98.0, 99.0, 100.0, 101.0, 102.0)]
    q = s.prepare(quotes(rows), close, pd.Series(0.0, days), dividends)
    assert abs(q.attrs["lost"] - 0.4) < 1e-9 and np.allclose(q.spot, true)
    assert np.allclose(q.forward, np.where(q.end == days[-1], true - 2, true))


def test_dividend_leaves_the_forward_and_ends_the_trade():
    """Strike 100, fund at 110, dividend of 1 on the day of expiry: the call is exercised the evening before."""
    days = pd.bdate_range("2021-02-15", "2021-03-19")
    sale, eve, end = days[0], days[-2], days[-1]
    close = pd.Series(110.0, days)
    close[sale], close[end] = 100.0, 109.0
    mid = {d: (3.0, 3.5) if d == sale else (10.0 + 0.3, 0.3) for d in days[:-1]} | {eve: (10.0, 0.02)}
    q = s.prepare(quotes([(d, end, 100.0, *m) for d, m in mid.items()]), close, pd.Series(0.0, days), pd.Series([1.0], [end]))
    assert np.allclose(q.forward, close[q.day] - 1)                      # the dividend is in the forward every day before it is paid
    assert q.exercise.notna().sum() == 1 and q.day[q.exercise.notna()].item() == eve
    k, T, _ = s.build(q, close)
    pnl, _ = s.play(T, 0.0, 0.0, "daily", 0.0)
    assert k.early.all() and np.isfinite(T["x"][0]).sum() == len(days) - 2           # the last day is never reached
    delta = straddle(0.99, T["iv"][0, 0], (len(days) - 1) / YEAR)[1]
    assert abs(pnl[0][np.isfinite(pnl[0])].sum() * 6.5 / 100 - (6.5 + delta * 10 - 10 - 0.03)) < 1e-9        # premium + first hedge - exercise - put bought back


def test_put_is_exercised_for_its_interest():
    days = pd.bdate_range("2021-02-15", "2021-03-19")
    close = pd.Series(90.0, days)
    rows = quotes([(days[0], days[-1], 100.0, 0.05, 10.0), (days[0], days[-1], 95.0, 0.60, 5.2), (days[0], days[-1], 85.0, 5.3, 0.05)])
    q = s.prepare(rows, close, pd.Series(0.05, days), pd.Series([], pd.DatetimeIndex([]), dtype=float)).set_index("strike")
    assert abs(q.exercise[100.0] - 10.06) < 1e-9 and q.exercise[[95.0, 85.0]].isna().all()        # interest of 0.44: more than the call at 100, less than the call at 95


@pytest.mark.parametrize("share,rule", [(0.0, "daily"), (0.0, "band"), (1 / 3, "band")])
def test_tables_and_loop_give_the_same_result(sold, share, rule):
    """The loop of real_quotes.py, written apart, must agree trade by trade."""
    _, close, k, T, _ = sold
    slope = pd.Series(-0.8, close.index)
    pnl, trades = s.play(T, s.on_days(slope, T["day"]), share, rule, 0.125)
    for j in range(0, len(k), 12):
        n = np.isfinite(T["x"][j]).sum()
        f, mid = T["x"][j, :n] * k.strike[j], T["mid"][j, :n] * k.strike[j]
        p = pd.DataFrame({"day": T["day"][j, :n], "left": T["left"][j, :n], "f": f, "mid": mid, "bid": mid, "iv": T["iv"][j, :n]})
        one, count = play_one({"path": p, "strike": k.strike[j], "end": close[k.end[j]]}, slope, share, rule)
        assert np.allclose(one, pnl[j, :n], atol=1e-9) and count == trades[j]


def test_every_rule_matches_the_first_study():
    """With prices from the model and a constant vol, the tables must give the P&L of hedging.py for each rule."""
    rng, days = np.random.default_rng(2), pd.bdate_range("2015-01-01", periods=300)
    price = pd.Series(4000 * np.exp(np.cumsum(rng.normal(0, 0.012, 300))), days)
    paths, vol, level, _ = trades(price, pd.Series(0.2, days))
    x, v = paths[:, :-1], np.repeat(vol[:, None], DAYS, 1)
    T = {"x": x, "left": np.tile(np.arange(DAYS, 0, -1.0), (len(x), 1)), "iv": v, "end": paths[:, -1], "payoff": np.abs(paths[:, -1] - 1), "strike": level}
    for rule in [*RULES.values(), 0.05, 0.30]:
        one, _, count = hedge(paths, vol, level, rule)
        pnl, n = s.play(T, 0.0, 0.0, rule, 0.125, model_vol=v)
        assert np.allclose(pnl.sum(1), one, atol=1e-9) and np.array_equal(n, count), rule


def test_ratio_and_its_interval():
    rng, sold = np.random.default_rng(1), pd.bdate_range("2010-01-01", "2019-12-31")
    a = rng.normal(0, 1, len(sold))
    assert np.allclose(s.ratio(1.1 * a, a, sold, 200), 1.1)
    r, lo, hi = s.ratio(1.2 * rng.normal(0, 1, len(sold)), a, sold, 1000)
    assert lo < 1.2 < hi and hi - lo < 0.25


def test_study_finds_what_was_put_in(world):
    rules, rows, _, info, *_ = s.study("SPY", [2021])
    assert info["dropped"] == 0 and abs(info["level_mean"] - 0.85) < 0.01
    assert info["slope_own_low"] < -0.8 < info["slope_own_high"] and abs(info["share_of_vol_index"] - 1) < 0.15
    assert abs(info["smile"]) < 0.02                                      # every strike has the same vol here
    assert rules.daily_ratio["full correction, daily"] < 0.97
    assert rules.hedges["plain delta, band 0.10"] < 0.7 * rules.hedges["plain delta, daily"]
    assert rows.straddles["2021"] == info["straddles"]

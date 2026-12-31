"""The reader and the study run on a made-up zip in the vendor's layout, where vols and rate are known."""
import math
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pricing import YEAR, straddle, vol_slope  # noqa: E402
from real_quotes import build_trades, forwards, play, read_quotes, report, straddle_vol, study  # noqa: E402

RATE, SPREAD = 0.03, 0.01


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    rng = np.random.default_rng(3)
    days = pd.bdate_range("2020-01-01", "2022-12-30")
    r = rng.normal(0, 0.012, len(days))
    v = np.empty(len(days))
    v[0] = 0.20
    for i in range(1, len(days)):
        v[i] = np.clip(v[i - 1] - 0.8 * r[i] + 0.05 * (0.20 - v[i - 1]), 0.10, 0.60)
    s = pd.Series(4000 * np.exp(np.cumsum(r)), days)
    market = pd.DataFrame({"SPX": s, "VIX": 100 * v / 0.85}, days)
    path = tmp_path_factory.mktemp("z") / "sample.zip"
    use = days[days >= "2022-07-01"]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for d in use:
            rows = []
            for e in [x for x in use if 0 <= (x - d).days <= 40] + [d + pd.Timedelta(days=300)]:
                n = ((use > d) & (use <= e)).sum() if e in use else 206
                t, left = max(n, 1e-6) / YEAR, (e - d).days
                f, df = s[d] * math.exp(RATE * left / 365), math.exp(-RATE * left / 365)
                k = np.arange(round(s[d] / 25) * 25 - 500, round(s[d] / 25) * 25 + 501, 25.0)
                st = straddle(f / k, market.VIX[d] / 100 * 0.85, t)[0] * k
                for ty, m in (("call", (st + f - k) / 2), ("put", (st - f + k) / 2)):
                    m = np.maximum(m * df, 0.05)
                    rows.append(pd.DataFrame({"contract": "x", "underlying": "SPXW", "expiration": e.date(), "type": ty, "strike": k, "quote_date": d.date(),
                                              "bid": m * (1 - SPREAD), "ask": m * (1 + SPREAD), "underlying_close": s[d], "settlement_time": "PM"}))
            rows.append(rows[0].assign(underlying="TSLA", underlying_close=200.0))
            z.writestr(f"sample/options_{d:%Y-%m-%d}.csv", pd.concat(rows).to_csv(index=False))
    q, close = read_quotes(path)
    return q, close, market


@pytest.fixture(scope="module")
def sold(world):
    q, close, _ = world
    f = forwards(q, close)
    return f, build_trades(q, close, f)[0]


@pytest.fixture(scope="module")
def result(world):
    return study(*world)


def test_forward_rate_and_vol_are_recovered(world, sold):
    _, close, market = world
    f, t = sold
    day, e = f.index[10]
    assert abs(f.forward.iloc[10] / (close[day] * math.exp(RATE * (e - day).days / 365)) - 1) < 1e-4
    p = t[5]["path"]
    near = (p.f / t[5]["strike"] - 1).abs().to_numpy() < 0.03          # far from the strike the price says little about vol
    assert near.sum() > 5 and np.allclose(p.iv[near].to_numpy(), 0.85 * market.VIX.reindex(p.day).to_numpy()[near] / 100, atol=2e-3)
    assert abs(straddle_vol(straddle(np.array([1.02]), 0.23, 0.1)[0][0] * 4000, 4080, 4000, 0.1) - 0.23) < 1e-6


def test_model_and_quotes_agree_when_quotes_follow_the_model(world, sold):
    market, t = world[2], sold[1]
    slope = vol_slope(market.SPX, 0.85 * market.VIX / 100)
    for x in t[::15]:
        real, model = play(x, slope, 0.0, "daily")[0], play(x, slope, 0.0, "daily", 0.85 * market.VIX / 100)[0]
        assert abs(real.sum() + 100 * SPREAD - model.sum()) < 1.0       # one side of the spread apart


def test_study_finds_what_was_put_in(result):
    tab, info, first = result
    assert abs(info["ratio"] - 0.85) < 0.005 and abs(info["half_spread_pct"] - 1) < 0.05
    assert abs(info["share"] - 1) < 0.15 and info["model_corr"] > 0.99
    assert info["own_low"] < -0.8 < info["own_high"]                          # the market was built with this slope
    assert tab.loc["full correction, daily", "daily risk"] < 0.97 * tab.loc["plain delta, daily", "daily risk"]
    assert tab.loc["plain delta, band 0.10", "hedge trades"] < tab.loc["plain delta, daily", "hedge trades"]
    ratio = tab["model risk at expiry"] / tab["risk at expiry"]               # here the quotes follow the model, so both must agree
    assert ratio.between(0.97, 1.03).all()
    assert "bid" in report(tab, info)


def test_payoff_uses_the_close_of_the_expiry_day(world, sold):
    close, t = world[1], sold[1][0]
    assert t["end"] == close[t["expiry"]] and t["path"].day.max() < t["expiry"]


def test_table_reads_well(result, capsys):
    tab, info, _ = result
    print(report(tab, info))
    assert capsys.readouterr().out.count("|") > 60

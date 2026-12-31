"""The same trades on eighteen years of real option quotes: SPY from 2008 to 2025, with the crashes of 2008 and 2020. QQQ and IWM as a second look.

    python spy_quotes.py        SPY
    python spy_quotes.py all    SPY, QQQ and IWM

The quotes come from the "Historic Options Dataset" of P. Dubach. They are not downloaded by this script, see "Data" in README.md. The files are read in data/private/spy, qqq and iwm, which git ignores.
The rules are those of real_quotes.py, with one difference: the funds pay dividends and their options can be exercised early, so prepare() builds the forward from the real dividends and says when an option should be exercised. Everything is computed on tables (one row per straddle, one column per day), because there are thousands of them.
"""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from market_data import load
from pricing import RISK_AVERSION, YEAR, interval, straddle, vol_slope

ROOT = Path(__file__).resolve().parent
PRIVATE = ROOT / "data" / "private"
FUNDS = {"SPY": ("SPX", "VIX", 0.0125, 2008), "QQQ": ("NDX", "VXN", 0.003, 2011), "IWM": ("RUT", "RVX", 0.005, 2008)}       # index, vol index, half tick, first year
TARGET, NEAREST, FARTHEST = 30, 26, 35                      # calendar days to expiry when sold, as in real_quotes.py
COMMON = "2011-04-18"                                       # first sale on QQQ
CRASHES = {"Sept. 2008 to March 2009": ("2008-09-01", "2009-03-31"), "Feb. to April 2020": ("2020-02-01", "2020-04-30")}
HEDGES = {"plain delta, daily": (0.0, "daily"), "plain delta, every 2 days": (0.0, 2), "plain delta, weekly": (0.0, 5), "plain delta, band 0.10": (0.0, "band"),
          "a third of the correction, daily": (1 / 3, "daily"), "a third of the correction, band 0.10": (1 / 3, "band"), "full correction, daily": (1.0, "daily"),
          "plain delta, every 10 days": (0.0, 10), "plain delta, never": (0.0, 10**6), "plain delta, Whalley-Wilmott": (0.0, "ww"),
          "plain delta, band 0.05": (0.0, 0.05), "plain delta, band 0.15": (0.0, 0.15), "plain delta, band 0.20": (0.0, 0.20), "plain delta, band 0.30": (0.0, 0.30),
          "quarter correction, daily": (0.25, "daily"), "half correction, daily": (0.5, "daily"), "full correction, band 0.10": (1.0, "band")}


def file(fund, name):
    path = PRIVATE / fund.lower() / f"{name}.parquet"
    if not path.exists():
        sys.exit(f"Missing: {path}\nThe option quotes are not part of this project. To get them, see \"Data\" in README.md.")
    return path


def read_year(fund, year):
    """One row per day, expiry and strike, with the bid and ask of the call and of the put, at most 35 days to expiry.

    A bid of zero is kept: far from the money it is the real quote. Dropping it would remove the trades that moved the most.
    """
    d = pd.read_parquet(file(fund, f"options_{year}"), columns=["date", "expiration", "strike", "type", "bid", "ask"])
    d["day"], d["expiry"] = pd.to_datetime(d.date), pd.to_datetime(d.expiration)
    d = d[(d.expiry - d.day).dt.days.between(0, FARTHEST) & (d.ask > d.bid) & (d.bid >= 0)]
    c, p = (d[d.type == t][["day", "expiry", "strike", "bid", "ask"]] for t in ("call", "put"))
    return c.merge(p, on=["day", "expiry", "strike"], suffixes=("_c", "_p"))


def closes(fund):
    u = pd.read_parquet(file(fund, "underlying_prices"), columns=["date", "close"])
    return pd.Series(u.close.to_numpy(float), pd.to_datetime(u.date)).sort_index()


def implied_vol(price, x, t):
    """Vol of a straddle of strike 1 on a forward x, undiscounted price. Bisection on whole arrays. Missing when no vol fits."""
    price, x, t = np.broadcast_arrays(np.asarray(price, float), np.asarray(x, float), np.asarray(t, float))
    lo, hi = np.full(price.shape, 0.01), np.full(price.shape, 3.0)
    with np.errstate(invalid="ignore"):
        ok = (straddle(x, lo, t)[0] < price) & (price < straddle(x, hi, t)[0])
        for _ in range(45):
            mid = (lo + hi) / 2
            low = straddle(x, mid, t)[0] < price
            lo, hi = np.where(low, mid, lo), np.where(low, hi, mid)
    return np.where(ok, (lo + hi) / 2, np.nan)


def price_at_quotes(q):
    """Price of the fund at the time of the option quotes, one value a day, and the part of a dividend that put-call parity forgets.

    The options are quoted after the closing price of the fund, and the fund can move in between. So its price is read by parity in the nearest expiry that comes before the next dividend:
    early exercise has almost no value there. When a dividend comes before every expiry, the nearest one is used, less the part of the dividend that parity usually forgets (measured on the other days).
    """
    g = q[(q.left > 0) & (q.bid_c > 0) & (q.bid_p > 0)]
    g = g.assign(off=(g.strike / g.spot - 1).abs(), price=g.df * (g.strike + g.ahead) + (g.bid_c + g.ask_c - g.bid_p - g.ask_p) / 2)
    g = g[g.off < 0.06].sort_values(["day", "expiry", "off"]).groupby(["day", "expiry"]).head(4).groupby(["day", "expiry"])
    g = g.agg(price=("price", "median"), strikes=("price", "size"), ahead=("ahead", "first")).query("strikes == 4").reset_index()
    before, over = (g[k].drop_duplicates("day").set_index("day") for k in (g.ahead == 0, g.ahead > 0))
    lost = ((over.price - before.price) / over.ahead).median()
    lost = 0.0 if np.isnan(lost) else lost
    return before.price.combine_first(over.price - lost * over.ahead), lost


def prepare(q, close, bill, dividends):
    """Adds what the study needs for each day, expiry and strike: forward, discount, trading days left, vol, and whether an option should be exercised at this close.

    The forward is the price of the fund carried at the bill rate, less the dividends until expiry.
    """
    days = close.index
    q = q[(q.expiry <= days[-1]) & q.day.isin(days)]            # the result must be known
    last = days[np.clip(days.searchsorted(q.expiry, side="right") - 1, 0, None)]             # Saturday expiries settle on Friday, holidays on the day before
    q = q.assign(end=last, spot=close.reindex(q.day).to_numpy())
    here = days.searchsorted(q.day)
    q["left"] = days.searchsorted(q.end) - here
    q["df"] = np.exp(-bill.reindex(q.day, method="ffill").to_numpy() * (q.expiry - q.day).dt.days / 365)
    ex, total = dividends.index, np.r_[0, dividends.cumsum()]
    paid = lambda a, b: total[ex.searchsorted(b, side="right")] - total[ex.searchsorted(a, side="right")]         # ex-dates after a, up to b
    q["ahead"] = ahead = np.round(paid(q.day, q.end), 6)
    tomorrow = np.where(q.left > 0, paid(q.day, days[np.minimum(here + 1, len(days) - 1)]), 0)
    price, q.attrs["lost"] = price_at_quotes(q)
    q["spot"] = price.reindex(q.day).fillna(close.reindex(q.day)).to_numpy()
    q["forward"] = q.spot / q.df - ahead
    q["mid"] = (q.bid_c + q.ask_c + q.bid_p + q.ask_p) / 2
    call, put, interest = (q.bid_c + q.ask_c) / 2, (q.bid_p + q.ask_p) / 2, q.strike * (1 - q.df)
    q["european"] = np.where(q.strike >= q.forward, 2 * call, 2 * put) / q.df + (q.strike - q.forward).abs()       # straddle rebuilt from the option out of the money
    call_out = (q.spot > q.strike) & (tomorrow > put + interest)
    put_out = (q.spot < q.strike) & (interest > call + ahead)
    q["exercise"] = np.where(call_out, q.spot - q.strike + q.ask_p, np.where(put_out, q.strike - q.spot + q.ask_c, np.nan))      # cost of closing the trade when one option is exercised
    return q


def build(q, close, early=True):
    """One straddle a day, followed to expiry or to early exercise. Returns the sales, and tables with one row per straddle and one column per day."""
    q = q[q.left > 0]
    away = (q.expiry - q.day).dt.days
    s = q[away.between(NEAREST, FARTHEST)].assign(far=(away - TARGET).abs(), off=(q.strike - q.forward).abs())
    s = s[(s.bid_c > 0) & (s.bid_p > 0)].sort_values(["day", "far", "expiry", "off", "strike"]).drop_duplicates("day").reset_index(drop=True)
    s = s[["day", "expiry", "end", "strike", "left"]].rename(columns={"day": "sold", "left": "length"}).assign(trade=np.arange(len(s)))
    path = s.merge(q.drop(columns="end"), on=["expiry", "strike"])
    path = path[path.day >= path.sold].sort_values(["trade", "day"])
    seen = path.groupby("trade").size()
    keep = s[(s.length - s.trade.map(seen)) <= 2]
    dropped = len(s) - len(keep)
    path = path[path.trade.isin(keep.trade)]
    path["col"] = path.groupby("trade").cumcount()
    stop = path[path.exercise.notna() & (path.col > 0) & early].drop_duplicates("trade").set_index("trade")
    path = path[path.col < path.trade.map(stop.col).fillna(np.inf)]
    keep = keep.set_index("trade")
    table = lambda c: path.pivot(index="trade", columns="col", values=c).to_numpy(float)
    k = keep.strike.to_numpy()[:, None]
    T = {"x": table("forward") / k, "mid": table("mid") / k, "left": table("left"), "day": path.pivot(index="trade", columns="col", values="day").to_numpy()}
    first = path[path.col == 0]
    T["spread"] = ((first.mid - first.bid_c - first.bid_p) / first.mid).to_numpy()
    end = pd.Series(close.reindex(keep.end).to_numpy(), keep.index)
    payoff = (end - keep.strike).abs()
    T["end"] = stop.forward.reindex(keep.index).fillna(end).to_numpy() / k[:, 0]
    T["payoff"] = stop.exercise.reindex(keep.index).fillna(payoff).to_numpy() / k[:, 0]
    T["iv"] = pd.DataFrame(implied_vol(table("european") / k, T["x"], T["left"] / YEAR)).ffill(axis=1).where(np.isfinite(T["x"])).to_numpy()
    T["strike"] = k[:, 0]
    keep["early"] = keep.index.isin(stop.index)
    good = np.isfinite(T["iv"][:, 0])
    return keep[good].reset_index(drop=True), {n: v[good] for n, v in T.items()}, dropped + int((~good).sum())


def on_days(series, day):
    """Values of a daily series on a table of dates."""
    out = np.full(day.shape, np.nan)
    ok = ~np.isnat(day)
    out[ok] = series.reindex(pd.DatetimeIndex(day[ok]), method="ffill").to_numpy()
    return out


def play(T, slope, share, rule, half_tick, model_vol=None, sale_vol=False, volume=False):
    """Daily P&L of each short straddle in % of the premium at the mid, and number of hedge trades. The spread paid at the sale is left out.

    rule: "daily", a number of days, "band" (0.10), a width of band such as 0.05, or "ww" (Whalley-Wilmott, as in first_study/hedging.py).
    slope, model_vol: tables on the same days. With model_vol, the option is priced with this vol instead of the quotes, as in the first study.
    sale_vol: the delta keeps the vol of the day of sale. volume: also returns the number of futures traded for one straddle.
    """
    x, t = T["x"], T["left"] / YEAR
    iv = T["iv"] if model_vol is None else model_vol
    price = T["mid"] if model_vol is None else straddle(x, iv, t)[0]
    n, m = np.isfinite(x).sum(1), x.shape[1]
    after = lambda a, end: np.where(np.arange(m) == n[:, None] - 1, end[:, None], np.c_[a[:, 1:], np.full(len(a), np.nan)])
    next_x, next_price = after(x, T["end"]), after(price, T["payoff"])
    used = np.where(np.isfinite(iv), iv[:, :1], np.nan) if sale_vol else iv
    _, delta, gamma = straddle(x, used, t)
    target = delta + share * gamma * x * used * t * slope
    fee, held, pnl, trades, traded = (half_tick / T["strike"]), np.zeros(len(x)), np.full(x.shape, np.nan), np.zeros(len(x)), np.zeros(len(x))
    width = {"band": 0.10}.get(rule, rule)
    calendar = {"daily": 1}.get(rule, rule) if rule == "daily" or isinstance(rule, int) else None
    for i in range(m):
        on = i < n
        if rule == "ww":
            free = (1.5 * fee * x[:, i] * gamma[:, i] ** 2 * price[:, 0] / RISK_AVERSION) ** (1 / 3)
            new = np.where(on, np.clip(held, target[:, i] - free, target[:, i] + free), held)
        else:
            go = np.abs(target[:, i] - held) > width if calendar is None else np.full(len(x), i % calendar == 0)
            new = np.where(on & go, target[:, i], held)
        cost = fee * (np.abs(new - held) + np.where(i == n - 1, np.abs(new), 0))
        trades += on & (np.abs(new - held) > 1e-12)
        traded += np.abs(new - held) + np.where(i == n - 1, np.abs(new), 0)
        held = new
        pnl[:, i] = np.where(on, price[:, i] - next_price[:, i] + held * (next_x[:, i] - x[:, i]) - cost, np.nan)
    return (100 * pnl / price[:, :1], trades, traded) if volume else (100 * pnl / price[:, :1], trades)


def ratio(a, b, sold, n=5000):
    """Standard deviation of a over that of b, with its 95% interval. Whole quarters are drawn, by date of sale. a, b: one row per straddle."""
    a, b = (np.asarray(z, float).reshape(len(sold), -1) for z in (a, b))
    part = pd.DataFrame({"n": np.isfinite(a).sum(1), "a": np.nansum(a, 1), "aa": np.nansum(a**2, 1), "b": np.nansum(b, 1), "bb": np.nansum(b**2, 1)})
    q = part.groupby(pd.PeriodIndex(sold, freq="Q")).sum().to_numpy(float)
    sd = lambda s: np.sqrt((s[..., 2] / s[..., 0] - (s[..., 1] / s[..., 0]) ** 2) / (s[..., 4] / s[..., 0] - (s[..., 3] / s[..., 0]) ** 2))
    draws = sd(q[np.random.default_rng(0).integers(0, len(q), (n, len(q)))].sum(1))
    return float(sd(q.sum(0))), *np.percentile(draws, [2.5, 97.5])


def read_fund(fund, years=None):
    index, vol, _, start = FUNDS[fund]
    close, bill, dividends = closes(fund), load("BILL") / 100, load(f"{fund} dividends")
    q = prepare(pd.concat([read_year(fund, y) for y in (years or range(start, 2026))], ignore_index=True), close, bill, dividends)
    return q, close, load(index), load(vol) / 100


def smile(q):
    """At-the-money vol and slope of the smile (vol by log strike) for each day and expiry, from strikes 2.5% below, at and above the forward."""
    q = q[(q.left >= 5) & (q.bid_c > 0) & (q.bid_p > 0)]
    out = {}
    for name, m in (("low", 0.975), ("atm", 1.0), ("high", 1.025)):
        g = q.assign(off=(q.strike / q.forward - m).abs()).sort_values(["day", "expiry", "off"]).drop_duplicates(["day", "expiry"])
        g = g[g.off < 0.01]
        out[name] = pd.Series(implied_vol(g.european / g.strike, g.forward / g.strike, g.left / YEAR), pd.MultiIndex.from_frame(g[["day", "expiry"]]))
    v = pd.DataFrame(out)
    return pd.DataFrame({"atm": v.atm, "smile": (v.high - v.low) / math.log(1.025 / 0.975)})


def moves(q, T, index):
    """Daily changes of at-the-money vol (same expiry) and of the vol of the straddles sold (same strike), with the index return of the day."""
    r, days = np.log(index).diff(), index.index
    v = smile(q)
    a = v.reset_index()
    a["before"] = days[np.clip(days.searchsorted(a.day) - 1, 0, None)]
    a = a.join(v.atm.rename("old"), on=["before", "expiry"])
    atm = pd.DataFrame({"day": a.day, "dv": a.atm - a.old, "smile": a.smile, "r": r.reindex(a.day).to_numpy()})
    d, iv, left = T["day"], T["iv"], T["left"]
    pos = np.where(np.isnat(d), -9, days.searchsorted(np.where(np.isnat(d), days[0].to_datetime64(), d)))
    ok = (np.diff(pos, axis=1) == 1) & (left[:, 1:] >= 5)
    own = pd.DataFrame({"day": d[:, 1:][ok], "dv": np.diff(iv, axis=1)[ok], "r": r.reindex(pd.DatetimeIndex(d[:, 1:][ok])).to_numpy()})
    return atm.dropna(), own.dropna()


def slope_interval(d, n=2000):
    """Slope of dv on r, with its 95% interval. Whole months are drawn."""
    g = d.assign(rr=d.r**2, rv=d.r * d.dv).groupby(d.day.dt.to_period("M")).agg(k=("r", "size"), r=("r", "sum"), v=("dv", "sum"), rr=("rr", "sum"), rv=("rv", "sum")).to_numpy(float)
    f = lambda s: (s[..., 4] - s[..., 1] * s[..., 2] / s[..., 0]) / (s[..., 3] - s[..., 1] ** 2 / s[..., 0])
    return float(f(g.sum(0))), *np.percentile(f(g[np.random.default_rng(0).integers(0, len(g), (n, len(g)))].sum(1)), [2.5, 97.5])


def study(fund, years=None):
    q, close, index, vol = read_fund(fund, years)
    sold, T, dropped = build(q, close)
    half_tick, date = FUNDS[fund][2], pd.DatetimeIndex(sold.sold)
    slope = on_days(vol_slope(index, (0.85 * vol).reindex(index.index)), T["day"])
    runs = {n: play(T, slope, s, r, half_tick, volume=True) for n, (s, r) in HEDGES.items()}
    total = {n: pd.Series(np.nansum(x[0], 1), date) for n, x in runs.items()}
    base, paid, model = "plain delta, daily", 100 * T["spread"], on_days(0.85 * vol, T["day"])
    rules, share = {}, lambda k, a, b=base: total[a][k].std() / total[b][k].std()
    flat = play(T, slope, 0.0, "daily", half_tick, model)[0]
    for n, (x, count, traded) in runs.items():
        e, d = ratio(total[n], total[base], date), ratio(x, runs[base][0], date)
        net = total[n] - paid
        lo, hi = interval(net)
        gain = net - (total[base] - paid)
        y = play(T, slope, *HEDGES[n], half_tick, model)[0]
        rules[n] = {"mean": net.mean(), "mean_low": lo, "mean_high": hi, "against_daily": gain.mean(), "against_low": interval(gain)[0], "against_high": interval(gain)[1], "expiry_risk": total[n].std(), "expiry_ratio": e[0], "expiry_low": e[1], "expiry_high": e[2],
                    "daily_risk": np.nanstd(x), "daily_ratio": d[0], "daily_low": d[1], "daily_high": d[2], "worst5": net[net <= net.quantile(0.05)].mean(), "worst": net.min(), "hedges": count.mean(), "volume": traded.mean(),
                    "correlation_with_model": np.corrcoef(np.nansum(y, 1), total[n])[0, 1], "model_expiry_ratio": np.nansum(y, 1).std() / np.nansum(flat, 1).std(), "model_daily_ratio": np.nanstd(y) / np.nanstd(flat)}
    band, band3, third = "plain delta, band 0.10", "a third of the correction, band 0.10", "a third of the correction, daily"
    inside = ~sold.expiry.dt.month.isin([3, 6, 9, 12]).to_numpy()
    both, two = np.asarray(date >= COMMON), "plain delta, every 2 days"
    extra = {"band, period common to the three funds": ratio(total[band][both], total[base][both], date[both]),
             "band, daily risk, period common to the three funds": ratio(runs[band][0][both], runs[base][0][both], date[both]),
             "every 2 days, period common to the three funds": ratio(total[two][both], total[base][both], date[both]),
             "band, without quarterly expiries": ratio(total[band][inside], total[base][inside], date[inside]), "band with a third against daily with a third": ratio(total[band3], total[third], date),
             "band with a third against daily with a third, daily risk": ratio(runs[band3][0], runs[third][0], date), "band against every 2 days": ratio(total[band], total["plain delta, every 2 days"], date)}
    for name, table, early in (("band, only calls exercised early", q.assign(exercise=q.exercise.where(q.spot > q.strike)), True), ("band, no early exercise", q, False)):
        k, tables, _ = build(table, close, early)
        held = pd.DataFrame({r: np.nansum(play(tables, 0.0, 0.0, r, half_tick)[0], 1) for r in ("band", "daily")}, pd.DatetimeIndex(k.sold))
        extra[name] = ratio(held.band, held.daily, held.index)
        held = held.sub(100 * tables["spread"], axis=0)                  # the last one, with no early exercise, is also shown by period
    atm, own = moves(q, T, index)
    level = pd.Series(T["iv"][:, 0], date) / vol.reindex(date, method="ffill")
    parts = {str(y): date.year == y for y in sorted(set(date.year))} | {"July to November 2022": (date >= "2022-07-01") & (date <= "2022-11-30")} | {n: (date >= a) & (date <= b) for n, (a, b) in CRASHES.items()}
    line = lambda d: float(np.polyfit(d.r, d.dv, 1)[0]) if len(d) > 20 else np.nan
    rows = {}
    for name, k in parts.items():
        if k.sum() < 10:
            continue
        lo, hi = date[k].min(), date[k].max()
        a, o = (d[d.day.between(lo, hi)] for d in (atm, own))
        rows[name] = {"straddles": k.sum(), "band_expiry": share(k, band), "band_daily": np.nanstd(runs[band][0][k]) / np.nanstd(runs[base][0][k]), "two_days_expiry": share(k, "plain delta, every 2 days"),
                      "hedges_band": runs[band][1][k].mean(), "third_expiry": share(k, third), "third_daily": np.nanstd(runs[third][0][k]) / np.nanstd(runs[base][0][k]),
                      "full_expiry": share(k, "full correction, daily"), "full_daily": np.nanstd(runs["full correction, daily"][0][k]) / np.nanstd(runs[base][0][k]),
                      "band_expiry_held": held.loc[lo:hi].band.std() / held.loc[lo:hi].daily.std(), "worst_daily_held": held.loc[lo:hi].daily.min(), "worst_band_held": held.loc[lo:hi].band.min(),
                      "mean_band": (total[band] - paid)[k].mean(), "worst_daily": (total[base] - paid)[k].min(), "worst_band": (total[band] - paid)[k].min(),
                      "atm_vol_over_index": level[k].median(), "slope_atm": line(a), "smile": a.smile.mean(), "slope_own": line(o)}
    net = total[band] - paid
    info = {"straddles": len(sold), "dropped": dropped, "exercised_early": int(sold.early.sum()), "dividend_lost": q.attrs["lost"], "mean_band_if_not_exercised": held.band.mean(), "first": date[0].date(), "last": date[-1].date(), "level_mean": level.mean(), "level_median": level.median(), "level_to_2009": level[:"2009"].mean(), "level_from_2010": level["2010":].mean(), "spread_at_sale": np.median(paid), "sharpe_months": monthly_sharpe(net),
            **dict(zip(("slope_atm", "slope_atm_low", "slope_atm_high"), slope_interval(atm))), "smile": atm.smile.mean(), **dict(zip(("slope_own", "slope_own_low", "slope_own_high"), slope_interval(own))), "share_of_vol_index": share_of(own, vol_slope(index, (0.85 * vol).reindex(index.index)))}
    return pd.DataFrame(rules).T, pd.DataFrame(rows).T, extra, info, total, assumptions(T, slope, half_tick, date), runs_in_a_row(total, base)


def assumptions(T, slope, half_tick, date):
    """The band against daily hedging when one assumption changes at a time."""
    rows, every = {}, np.ones(len(date), bool)
    for name, tick, sale_vol, keep in (("base case", 1, False, every), ("no hedging cost", 0, False, every), ("hedging cost x5", 5, False, every), ("without 2008 and 2020", 1, False, ~np.isin(date.year, (2008, 2020))),
                                       ("delta keeps the vol of the day of sale", 1, True, every)):
        (day, n), (band, n_band) = (play(T, slope, 0.0, r, tick * half_tick, sale_vol=sale_vol) for r in ("daily", "band"))
        e, d = ratio(np.nansum(band, 1)[keep], np.nansum(day, 1)[keep], date[keep]), ratio(band[keep], day[keep], date[keep])
        gain = pd.Series(np.nansum(band, 1) - np.nansum(day, 1), date)[keep]
        rows[name] = {"risk_daily": np.nansum(day, 1)[keep].std(), "risk_band": np.nansum(band, 1)[keep].std(), "expiry_ratio": e[0], "expiry_low": e[1], "expiry_high": e[2], "daily_ratio": d[0], "daily_low": d[1], "daily_high": d[2],
                      "gain": gain.mean(), "gain_low": interval(gain)[0], "gain_high": interval(gain)[1], "hedges_daily": n[keep].mean(), "hedges_band": n_band[keep].mean()}
    return pd.DataFrame(rows).T


def runs_in_a_row(total, base, n=104):
    """Change in risk at expiry, in %, on every run of 104 sales in a row: what a short sample can show by luck."""
    out = {}
    for name in ("plain delta, band 0.10", "a third of the correction, daily", "full correction, daily"):
        w = 100 * (total[name].rolling(n).std() / total[base].rolling(n).std() - 1).dropna()
        out[name] = {"share_above_zero": 100 * (w > 0).mean(), "p5": w.quantile(0.05), "median": w.median(), "p95": w.quantile(0.95)}
    return pd.DataFrame(out).T


def monthly_sharpe(net):
    """Average result by month of sale, times the square root of 12: one position a month, split over the days of sale."""
    m = net.groupby(net.index.to_period("M")).mean()
    return float(m.mean() / m.std() * math.sqrt(12))


def share_of(own, slope):
    """Part of the move given by the vol index that reached the straddles sold: slope of dv on (slope x r)."""
    x = own.r * slope.reindex(own.day).to_numpy()
    ok = np.isfinite(x)
    return float((x * own.dv)[ok].sum() / (x[ok] ** 2).sum())


def figure(rows, path):
    """Year by year: the band and the calendar on the left, the two skew corrections on the right."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    blue, orange, ink, grey = "#257de0", "#f47230", "#333333", "#d9d9d9"
    names = [n for n in rows.index if n.isdigit()] + list(CRASHES)
    y = -np.arange(len(names), dtype=float) - 0.8 * np.array([not n.isdigit() for n in names])
    panels = [("Risk at expiry against daily hedging", "band_expiry", "band 0.10 (9 trades)", "two_days_expiry", "every 2 days (10 trades)"),
              ("Daily risk against the plain delta", "third_daily", "a third of the skew correction", "full_daily", "all of it")]
    fig, axes = plt.subplots(1, 2, figsize=(11, 6), sharey=True)
    for ax, (title, one, one_name, two, two_name) in zip(axes, panels):
        ax.hlines(y, rows.loc[names, one], rows.loc[names, two], color=grey, lw=1.2, zorder=1)
        ax.plot(rows.loc[names, one], y, "o", color=blue, ms=7, mec="white", mew=1, label=one_name, zorder=3)
        ax.plot(rows.loc[names, two], y, "o", color=orange, ms=7, mec="white", mew=1, label=two_name, zorder=2)
        ax.axvline(1, color=ink, lw=0.8, zorder=0)
        ax.set_title(title, loc="left", fontsize=10.5, pad=30)
        ax.legend(frameon=False, fontsize=8.5, loc="lower left", bbox_to_anchor=(-0.02, 1), ncol=2, handletextpad=0.2, columnspacing=1.2)
        ax.grid(axis="x", color=grey, lw=0.5)
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(length=0, labelsize=8.5)
    axes[0].set_yticks(y, names)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def figure_rules(tables, path):
    """tables: rules of each fund. Left: risk against number of trades on SPY. Right: the band and the calendar on the three funds."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    blue, orange, ink, grey = "#257de0", "#f47230", "#333333", "#d9d9d9"
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.3), gridspec_kw={"width_ratios": [1.15, 1]})
    r = tables["SPY"]
    for names, color, label, at in (([("daily", "every day"), ("every 2 days",) * 2, ("weekly", "every 5 days"), ("every 10 days",) * 2], orange, "fixed calendar", (7, 5)),
                                    ([(f"band {w}", w) for w in ("0.05", "0.10", "0.15", "0.20", "0.30")], blue, "only when delta has moved", (-6, -15))):
        x = r.loc[[f"plain delta, {n}" for n, _ in names]]
        a.plot(x.hedges, x.expiry_risk, "o-", color=color, lw=2, ms=7, mec="white", mew=1, label=label)
        for (_, text), h, y in zip(names, x.hedges, x.expiry_risk):
            a.annotate(text, (h, y), xytext=at, textcoords="offset points", fontsize=8.5, color=ink)
    a.set(xlim=(0, 25), ylim=(24, 62), xlabel="Hedge trades per straddle sold", ylabel="Risk at expiry, % of premium")
    a.set_title("SPY 2008-2025: same number of trades, less risk", loc="left", fontsize=10)
    a.legend(frameon=False, fontsize=8.5)
    for i, (fund, t) in enumerate(tables.items()):
        for name, label, color, up in (("plain delta, band 0.10", "band 0.10 (9 trades)", blue, 0.13), ("plain delta, every 2 days", "every 2 days (10 trades)", orange, -0.13)):
            q, y = t.loc[name], len(tables) - 1 - i + up
            b.plot([q.expiry_low, q.expiry_high], [y, y], color=color, lw=2, solid_capstyle="round")
            b.plot(q.expiry_ratio, y, "o", color=color, ms=7, mec="white", mew=1, label=label if i == 0 else None)
    b.axvline(1, color=ink, lw=0.8)
    b.axvline(1.05, color=ink, lw=0.8, ls=(0, (3, 3)))
    b.text(1.055, len(tables) - 0.45, "limit set in advance", fontsize=8, color=ink, va="center")
    b.set_yticks(range(len(tables)), list(tables)[::-1])
    b.set(ylim=(-0.95, len(tables) - 0.25), xlabel="Risk at expiry against daily hedging, 95% interval")
    b.set_title("The three funds", loc="left", fontsize=10)
    b.legend(frameon=False, loc="lower center", ncol=2, fontsize=8.5)
    for ax, side in ((a, "y"), (b, "x")):
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis=side, color=grey, lw=0.5)
        ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_rows", 60)
    for fund in (FUNDS if sys.argv[1:] == ["all"] else ["SPY"]):
        rules, rows, extra, info, total, tried, windows = study(fund)
        rules.to_csv(out / f"quotes_{fund.lower()}_rules.csv", float_format="%.4f")
        rows.to_csv(out / f"quotes_{fund.lower()}_periods.csv", float_format="%.4f")
        tried.to_csv(out / f"quotes_{fund.lower()}_assumptions.csv", float_format="%.4f")
        windows.to_csv(out / f"quotes_{fund.lower()}_windows.csv", float_format="%.1f")
        pd.DataFrame(extra, index=["ratio", "low", "high"]).T.to_csv(out / f"quotes_{fund.lower()}_checks.csv", float_format="%.4f")
        pd.Series({k: round(v, 4) if isinstance(v, float) else v for k, v in info.items()}).to_csv(out / f"quotes_{fund.lower()}_info.csv", header=["value"])
        if fund == "SPY":
            figure(rows, out / "real_years.png")
        b = rules.loc["plain delta, band 0.10"]
        ok = b.expiry_high < 1.05 and b.daily_high < 1.05 and b.hedges <= 0.6 * rules.hedges.iloc[0]
        print(f"\n===== {fund}: {'PASSES' if ok else 'DOES NOT PASS'}\n{rules.T.round(3).to_string()}\n\n{rows.round(3).to_string()}\n\n{tried.T.round(3).to_string()}\n\n{windows.round(1).to_string()}\n")
        for n, v in extra.items():
            print(n, np.round(v, 3))
        print("\n".join(f"{k}: {round(v, 3) if isinstance(v, float) else v}" for k, v in info.items()))
    done = {f: out / f"quotes_{f.lower()}_rules.csv" for f in FUNDS}
    if all(p.exists() for p in done.values()):
        figure_rules({f: pd.read_csv(p, index_col=0) for f, p in done.items()}, out / "real_rules.png")


if __name__ == "__main__":
    main()

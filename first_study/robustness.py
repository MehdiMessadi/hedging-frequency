"""First study, second part. Does the 0.10 band survive its weak points? Three tests described in PLAN.md: the skew, other markets, real option prices.

python first_study/robustness.py    downloads the indices if missing, writes first_study/results/robustness_*.csv and robustness.png
"""
import math

import numpy as np
import pandas as pd

from hedging import ROOT, hedge, sharpe, trades
from market_data import load
from pricing import DAYS, HALF_TICK, YEAR, cdf, interval, vol_slope

ATM = 0.85                       # at-the-money vol as a share of the vol index, as in hedging.py
STRIKE_GAP = 2.5                 # the PUT index takes the strike just below the market, on a grid of 5 points: 2.5 below on average
SHARE = 1 / 3                    # part of the move of at-the-money vol that reaches a fixed strike
VXO_FIX = math.sqrt(22 / 30)     # removes the trading-day conversion inside VXO
MARKETS = {                      # price, vol index, half tick in points (or in share of the price)
    "Nasdaq 100": ("NDX", "VXN", 0.125, None), "Russell 2000": ("RUT", "RVX", 0.05, None), "Dow Jones": ("DJI", "VXD", 0.5, None),
    "Gold": ("GLD", "GVZ", None, 1e-4), "Oil": ("USO", "OVX", None, 1e-4)}


def market(price, vol):
    p, v = load(price), load(vol) / 100
    p = p.loc[max(p.index[0], v.index[0]):]
    return p, v.reindex(p.index)


def risk_ratio(a, b, n=5000, block=63, seed=0):
    """Standard deviation of a over that of b, with its 95% interval. Three-month blocks, the same ones for both."""
    a, b = np.asarray(a), np.asarray(b)
    x = np.c_[a, a**2, b, b**2]
    c = np.r_[np.zeros((1, 4)), np.cumsum(np.r_[x, x[:block]], axis=0)]
    s = np.random.default_rng(seed).integers(0, len(a), (n, math.ceil(len(a) / block)))
    m = (c[s + block] - c[s]).sum(1) / (s.shape[1] * block)
    q = np.sqrt((m[:, 1] - m[:, 0] ** 2) / (m[:, 3] - m[:, 2] ** 2))
    return a.std() / b.std(), *np.percentile(q, [2.5, 97.5])


def compare(price, vol, points=HALF_TICK, of_price=None, slope=None, share=0.0):
    """Band 0.10 and every 2 days against every day, on the same options."""
    if slope is not None:
        vol = vol.where(slope.notna())
    paths, v, level, dates = trades(price, vol)
    skew = None if slope is None else share * np.lib.stride_tricks.sliding_window_view(slope.to_numpy(), DAYS + 1)[price.index.get_indexer(dates)]
    cost = (points if of_price is None else of_price * level) / HALF_TICK
    (day, paid, n), (band, paid_band, n_band), (two, _, n_two) = (hedge(paths, v, level, rule, cost, skew=skew) for rule in (1, "band", 2))
    tail = lambda x: np.sort(x)[: len(x) // 20].mean()
    part = lambda keep: band[keep].std() / day[keep].std() if keep.sum() > YEAR else np.nan      # at least a year of sales
    ratio, low, high = risk_ratio(band, day)
    row = {"options": len(day), "first": dates[0].date(), "last": dates[-1].date(), "std_daily": day.std(), "std_band": band.std(), "ratio": ratio, "low": low, "high": high,
           "ratio_to_2007": part(dates.year <= 2007), "ratio_from_2008": part(dates.year > 2007),
           "hedges_daily": n.mean(), "hedges_band": n_band.mean(), "cost_band_over_daily": paid_band.sum() / paid.sum() if paid.sum() else np.nan, "worst5_daily": tail(day), "worst5_band": tail(band),
           "mean_daily": day.mean(), "gain": (band - day).mean(), "gain_low": interval(band - day)[0], "gain_high": interval(band - day)[1]}
    row |= dict(zip(("two_days_ratio", "two_days_low", "two_days_high"), risk_ratio(two, day))) | {"hedges_two_days": n_two.mean()}
    row |= dict(zip(("band_over_two_days", "band_over_two_days_low", "band_over_two_days_high"), risk_ratio(band, two)))
    row["passes"] = bool(high < 1.05 and n_band.mean() <= 0.6 * n.mean())
    return row, pd.DataFrame({"daily": day, "band": band}, dates)


def put_price(s, k, vol, t, rate, dividend):
    """Black-Scholes put, in points."""
    f, q = s * math.exp((rate - dividend) * t), vol * math.sqrt(t)
    d = math.log(f / k) / q + q / 2
    return float(math.exp(-rate * t) * (k * cdf(q - d) - f * cdf(-d)))


def put_index_vol(gap=STRIKE_GAP):
    """At-the-money vol implied by the Cboe PUT index, once a month.

    The index owns Treasury bills worth the strike K at expiry and owes one put. Between the close after the day of the sale (0) and the last close before expiry (1):
        index(0) / index(1) = (K x exp(-rate x T) - put(0)) / (K x exp(-rate x t) - put(1))
    put(1) has one day to live and is almost its exercise value: it is priced with the VIX of that day. The only unknown left is put(0).
    Why not start on the day of the sale: the close published by Yahoo is wrong on several of these days in 2015.
    Other days are wrong too. `doubtful` marks the months that start or end on a day when the index repeats the day before, moves more than 1% against the S&P 500, or moves 2% more than it does.
    """
    put, spx, vix, bill = load("PUT"), load("SPX"), load("VIX"), load("BILL") / 100
    dividend = (np.log(load("SPXTR")).diff(YEAR) - np.log(spx.reindex(load("SPXTR").index)).diff(YEAR)).dropna()
    days, rows = put.index.intersection(spx.index).intersection(vix.index), []
    p, s = put.pct_change().reindex(days), spx.pct_change().reindex(days)
    wrong = (p == 0) | ((p * s < 0) & (p.abs() > 0.01)) | (p.abs() > s.abs() + 0.02)
    fridays = pd.date_range(days[0], days[-1], freq="WOM-3FRI")
    rolls = [days[days <= f][-1] for f in fridays]                       # the day before when the Friday is a holiday
    for sale, end in zip(rolls[:-1], rolls[1:]):
        start, last = days[days > sale][0], days[days < end][-1]
        rate, div, big_t, t = bill[:sale].iloc[-1], dividend[:sale].iloc[-1], (end - start).days / 365, (end - last).days / 365
        k = spx[sale] - gap
        premium = k * math.exp(-rate * big_t) - (k * math.exp(-rate * t) - put_price(spx[last], k, vix[last] / 100, t, rate, div)) * put[start] / put[last]
        lo, hi = 0.01, 3.0
        for _ in range(50):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if put_price(spx[start], k, mid, big_t, rate, div) < premium else (lo, mid)
        rows.append((start, (100 * mid if mid > 0.011 else np.nan) / vix[start], bool(wrong[start] or wrong[last])))
    return pd.DataFrame(rows, columns=["date", "ratio", "doubtful"]).set_index("date")


def figure(rows, vxo, quotes, path):
    """quotes: at-the-money vol of SPY options over VIX, by year, from spy_quotes.py."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    blue, orange, ink, grey = "#257de0", "#f47230", "#333333", "#d9d9d9"
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.3), gridspec_kw={"width_ratios": [1.15, 1]})
    for i, (name, r) in enumerate(rows.items()):
        y = len(rows) - 1 - i
        for key, lo, hi, color, up in (("ratio", "low", "high", blue, 0.13), ("two_days_ratio", "two_days_low", "two_days_high", orange, -0.13)):
            a.plot([r[lo], r[hi]], [y + up] * 2, color=color, lw=2, solid_capstyle="round")
            a.plot(r[key], y + up, "o", color=color, ms=7, mec="white", mew=1, label={"ratio": "band 0.10 (10 trades)", "two_days_ratio": "every 2 days (11 trades)"}[key] if i == 0 else None)
    a.axvline(1, color=ink, lw=0.8)
    a.axvline(1.05, color=ink, lw=0.8, ls=(0, (3, 3)))
    a.text(1.053, len(rows) - 0.42, "limit set in advance", fontsize=8, color=ink, va="center")
    a.set_yticks(range(len(rows)), list(rows)[::-1])
    a.set_ylim(-1.3, len(rows) - 0.2)
    a.set_xlabel("Risk against daily hedging (1 = same standard deviation), 95% interval")
    a.set_title("With the model, the band keeps the risk of daily hedging", loc="left", fontsize=10)
    a.legend(frameon=False, loc="lower center", ncol=2, fontsize=8.5)
    y = vxo.groupby(vxo.index.year).mean()
    b.axhline(ATM, color=ink, lw=0.8, ls=(0, (3, 3)))
    b.plot(y.index, y, color=blue, lw=2, label="VXO, S&P 100 options")
    b.plot(quotes.index, quotes, "o", color=orange, ms=6, mec="white", mew=0.8, label="real quotes, SPY options")
    b.text(1.01, ATM, "0.85", transform=b.get_yaxis_transform(), fontsize=8.5, color=ink, va="center")
    b.set_ylim(0.6, 1.1)
    b.set_ylabel("At-the-money vol / VIX, by year")
    b.set_title("0.85 x VIX is right on average, a little high since 2010", loc="left", fontsize=10)
    b.legend(frameon=False, loc="lower left", fontsize=8.5)
    for ax, side in ((a, "x"), (b, "y")):
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis=side, color=grey, lw=0.5)
        ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(path, dpi=150)


def main():
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    spx, vix = (x.loc["1990":] for x in market("SPX", "VIX"))
    vix = vix.reindex(spx.index)
    # A. the skew
    b = vol_slope(spx, ATM * vix, YEAR)
    skew, pnl = {}, {}
    for name, f in (("no skew", 0.0), ("a third of the vol move", SHARE), ("all of the vol move", 1.0)):
        skew[name], pnl[name] = compare(spx, ATM * vix, slope=b, share=f)
    lower = {k: risk_ratio(pnl[k]["daily"], pnl["no skew"]["daily"]) for k in list(pnl)[1:]}
    before = pd.DataFrame({"S&P 500, 1990-2007": compare(spx[:"2007"], ATM * vix[:"2007"])[0]}).T              # the years without quotes
    # B. other markets, with the delta of the first study, then with the skew
    other, other_skew = {}, {}
    for name, (p, v, points, of_price) in MARKETS.items():
        p, v = market(p, v)
        other[name] = compare(p, ATM * v, points, of_price)[0] | {"correlation_sp500": np.log(p).diff().corr(np.log(spx).diff())}
        s = vol_slope(p, ATM * v, YEAR)
        flat, x = compare(p, ATM * v, points, of_price, s, 0.0)[1], compare(p, ATM * v, points, of_price, s, SHARE)
        other_skew[name] = {"vol_slope": s.median(), "ratio": x[0]["ratio"], "low": x[0]["low"], "high": x[0]["high"]} | dict(
            zip(("skew_over_flat", "skew_low", "skew_high"), risk_ratio(x[1]["daily"], flat["daily"])))
    # C. the price of the option
    vxo = load("VXO") * VXO_FIX
    level = (vxo / load("VIX")).dropna().loc["1990":]
    put = put_index_vol()
    price = pd.DataFrame({f"{n} {a}-{z}": {"mean": q[a:z].mean(), "low": interval(q[a:z], block=b)[0], "high": interval(q[a:z], block=b)[1], "median": q[a:z].median(), "observations": len(q[a:z])}
                          for n, q, b, end in (("VXO", level, 63, "2021"), ("PUT", put.ratio.dropna(), 6, "2026"), ("PUT without doubtful months", put.ratio[~put.doubtful].dropna(), 6, "2026"))
                          for a, z in (("1990", end), ("1990", "2009"), ("2010", end))}).T                 # PUT starts in 1996
    years = pd.read_csv(ROOT.parent / "results" / "quotes_spy_periods.csv", index_col=0).atm_vol_over_index                   # written by spy_quotes.py
    years = years[years.index.str.isdigit()].rename(int)
    real, real_pnl = compare(spx, vxo.reindex(spx.index) / 100)
    sale = pd.DataFrame({f"{a}-{z}": {"mean": x.mean(), "low": interval(x)[0], "high": interval(x)[1], "sharpe": sharpe(x), "options": len(x)}
                         for a, z in (("1990", "2021"), ("1990", "1999"), ("2000", "2009"), ("2010", "2021")) for x in (real_pnl["band"][a:z],)}).T
    # every table behind the README
    tables = {"skew": pd.DataFrame(skew).T.assign(daily_risk_against_no_skew=pd.Series({k: v[0] for k, v in lower.items()}), daily_low=pd.Series({k: v[1] for k, v in lower.items()}),
                                                  daily_high=pd.Series({k: v[2] for k, v in lower.items()})),
              "markets": pd.DataFrame(other).T, "markets_skew": pd.DataFrame(other_skew).T, "option_price": price, "real_vol": pd.DataFrame({"at-the-money vol from VXO": real}).T,
              "real_vol_pnl": sale, "before_2008": before}
    pd.set_option("display.width", 200)
    for name, x in tables.items():
        x.to_csv(out / f"robustness_{name}.csv", float_format="%.4f")
        print(f"\n{name}\n{(x.T if x.shape[1] > 8 else x).to_string(float_format='{:.3f}'.format)}")
    figure({"S&P 500": skew["no skew"], "S&P 500, skew delta": skew["a third of the vol move"], **other}, level, years, out / "robustness.png")


if __name__ == "__main__":
    main()

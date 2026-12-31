"""First study, with option prices computed from VIX. Short one-month straddles on the S&P 500, same trades, different hedging rules.

python first_study/hedging.py    downloads the indices if missing, writes first_study/results/
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from pricing import DAYS, HALF_TICK, RISK_AVERSION, YEAR, interval, sp500_and_vix, straddle, vol_slope  # noqa: E402

RULES = {"every day": 1, "every 2 days": 2, "every 5 days": 5, "every 10 days": 10, "delta band 0.10": "band", "Whalley-Wilmott": "ww", "never": 10**6}


def hedge(paths, vol, level, rule, cost=1.0, daily_vol=None, skew=None):
    """P&L of short straddles in % of premium. paths: trades x (DAYS + 1), first column 1. level: index when sold.
    daily_vol: same shape as paths, vol used for the delta each day. By default the vol of the sale is kept.
    skew: same shape as paths, expected move of the vol of the option for a 100% move of the index. By default none.

    Returns P&L after costs, hedging cost, number of hedge trades.
    """
    n = paths.shape[1] - 1
    c = cost * HALF_TICK / level
    premium = straddle(np.ones(len(paths)), vol, n / YEAR)[0]
    held, pnl, paid, count = np.zeros(len(paths)), premium.copy(), np.zeros(len(paths)), np.zeros(len(paths))
    for i in range(n):
        s = paths[:, i]
        _, delta, gamma = straddle(s, vol if daily_vol is None else daily_vol[:, i], (n - i) / YEAR)
        if skew is not None:
            delta = delta + skew[:, i] * gamma * s * vol * (n - i) / YEAR      # vega / s = gamma x s x vol x time
        if isinstance(rule, int):
            new = delta if i % rule == 0 else held
        else:
            width = {"band": 0.10}.get(rule, rule) if rule != "ww" else (1.5 * c * s * gamma**2 * premium / RISK_AVERSION) ** (1 / 3)
            new = np.clip(held, delta - width, delta + width) if rule == "ww" else np.where(np.abs(delta - held) > width, delta, held)
        paid += c * np.abs(new - held)
        count += np.abs(new - held) > 1e-12
        held = new
        pnl += held * (paths[:, i + 1] - s)
    paid += c * np.abs(held)
    pnl -= np.abs(paths[:, -1] - 1) + paid
    return 100 * pnl / premium, 100 * paid / premium, count


def trades(price, vol):
    """One trade sold at EVERY close. They overlap; `start` gives the 21 groups that do not."""
    p, v = price.to_numpy(), vol.reindex(price.index).to_numpy()
    t = np.arange(len(p) - DAYS)
    t = t[np.isfinite(v[t])]
    w = np.lib.stride_tricks.sliding_window_view(p, DAYS + 1)[t]
    return w / w[:, :1], v[t], p[t], price.index[t]


def variance_ratio(r, k):
    """Variance of k-day moves over k times the variance of one-day moves. Below 1: the index zigzags. Above 1: it trends."""
    return float((r.rolling(k).sum().dropna() ** 2).mean() / (k * (r**2).mean()))


def table(price, vol, cost=1.0):
    paths, v, level, dates = trades(price, vol)
    out = {k: hedge(paths, v, level, r, cost) for k, r in RULES.items()}
    return pd.DataFrame({k: x[0] for k, x in out.items()}, dates), {k: (x[1].mean(), x[2].mean()) for k, x in out.items()}


def check(price, vol, cost=1.0, live=False):
    """Weekly and band rules against daily hedging under another assumption. live: delta recomputed with the vol of the day."""
    paths, v, level, dates = trades(price, vol)
    dv = np.lib.stride_tricks.sliding_window_view(vol.reindex(price.index).to_numpy(), DAYS + 1)[: len(paths)] if live else None
    ref = hedge(paths, v, level, 1, cost, dv)[0]
    row = {"std_daily": ref.std()}
    for name, rule in (("weekly", 5), ("band", "band")):
        x, _, count = hedge(paths, v, level, rule, cost, dv)
        lo, hi = interval(x - ref)
        row |= {f"{name}_minus_daily": (x - ref).mean(), f"{name}_low": lo, f"{name}_high": hi, f"{name}_std": x.std(), f"{name}_hedges": count.mean()}
    return row


def without(price, vol, years):
    """Same comparison, leaving out trades sold in some years."""
    keep = vol.where(~vol.index.year.isin(years))
    return check(price, keep)


def skew_delta(price, vol, share, rule=1):
    """Hedge with delta + share x vega x slope. Returns daily mark-to-market P&L (trades x days) and P&L at expiry, % of premium."""
    slide = lambda x: np.lib.stride_tricks.sliding_window_view(np.asarray(x), DAYS + 1)
    p, v, b = slide(price), slide(vol), slide(vol_slope(price, vol))
    ok = np.isfinite(b[:, 0])
    level, x, v, b = p[ok, 0], p[ok] / p[ok, :1], v[ok], b[ok]
    c, held, daily, paid = HALF_TICK / level, np.zeros(len(x)), [], np.zeros(len(x))
    premium = value = straddle(x[:, 0], v[:, 0], DAYS / YEAR)[0]
    for i in range(DAYS):
        t = (DAYS - i) / YEAR
        _, delta, gamma = straddle(x[:, i], v[:, i], t)
        vega = gamma * x[:, i] ** 2 * v[:, i] * t
        target = delta + share * vega * b[:, i] / x[:, i]
        new = target if rule == 1 else np.where(np.abs(target - held) > rule, target, held)
        fee = c * np.abs(new - held)
        held = new
        end = straddle(x[:, i + 1], v[:, i + 1], t - 1 / YEAR)[0] if i < DAYS - 1 else np.abs(x[:, -1] - 1)
        daily.append(value - end + held * (x[:, i + 1] - x[:, i]) - fee)
        value = end
    daily[-1] = daily[-1] - c * np.abs(held)
    daily = 100 * np.array(daily).T / premium[:, None]
    return pd.DataFrame(daily, price.index[: len(p)][ok]), pd.Series(daily.sum(1), price.index[: len(p)][ok])


def ratio_interval(a, b, n=3000, block=63, seed=0):
    """95% interval of std(a) / std(b) - 1. a, b: trades x days. Blocks of three months of trades."""
    a, b = np.asarray(a).reshape(len(a), -1), np.asarray(b).reshape(len(b), -1)
    k = len(a) // block
    m = lambda x: np.stack([np.add.reduceat(q, np.arange(0, k * block, block)) for q in ((x[: k * block] ** 2).sum(1), x[: k * block].sum(1))], 1)
    A, B, N = m(a), m(b), block * a.shape[1]
    i = np.random.default_rng(seed).integers(0, k, (n, k))
    sd = lambda M: np.sqrt(M[i, 0].sum(1) / (k * N) - (M[i, 1].sum(1) / (k * N)) ** 2)
    return np.percentile(sd(A) / sd(B) - 1, [2.5, 97.5])


def sharpe(g):
    """Yearly Sharpe ratio of trades that do not overlap: median of the 21 possible starting days."""
    return float(np.median([g.iloc[i::DAYS].mean() / g.iloc[i::DAYS].std() for i in range(DAYS)]) * math.sqrt(YEAR / DAYS))


def summary(p, extra):
    ref, rows = p["every day"], {}
    for k in p:
        d = p[k] - ref
        rows[k] = {"mean": p[k].mean(), "minus_daily": d.mean(), "low": interval(d)[0], "high": interval(d)[1], "std": p[k].std(),
                   "worst5": p[k][p[k] <= p[k].quantile(0.05)].mean(), "worst": p[k].min(), "cost": extra[k][0], "hedges": extra[k][1]}
    return pd.DataFrame(rows).T


def figure(tab, widths, r, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.1))
    fixed = tab.loc[["every day", "every 2 days", "every 5 days", "every 10 days"]]
    a.plot(fixed.hedges, fixed["std"], "o-", color="#f47230", label="fixed calendar")
    for k, q in fixed.iterrows():
        a.annotate(k, (q.hedges, q["std"]), xytext=(6, 6), textcoords="offset points", fontsize=8.5)
    w = pd.DataFrame(widths).T
    a.plot(w.hedges, w["std"], "o-", color="#257de0", label="only when delta has moved")
    for k, q in w.iterrows():
        a.annotate(f"{k:.2f}", (q.hedges, q["std"]), xytext=(-4, -14), textcoords="offset points", fontsize=8.5)
    a.set_ylim(22, 58)
    a.set_xlim(0, 25)
    a.set_xlabel("Hedge trades per option sold")
    a.set_ylabel("Standard deviation of the P&L, % of premium")
    a.set_title("Same number of trades, less risk (1990-2026)", loc="left", fontsize=10)
    a.legend(frameon=False)
    n = 5 * YEAR
    v = (r.rolling(5).sum() ** 2).rolling(n).mean() / (5 * (r**2).rolling(n).mean())
    b.plot(v.index, v, color="#257de0", lw=1.6)
    b.axhline(1, color="#333333", lw=0.8)
    b.text(pd.Timestamp("1994-01-01"), 1.35, "above 1: the index trends\nwaiting costs money", fontsize=8.5)
    b.text(pd.Timestamp("1956-01-01"), 0.72, "below 1: it zigzags\nwaiting pays", fontsize=8.5)
    b.set_title("Five-day against one-day variance, past five years", loc="left", fontsize=10)
    for ax in (a, b):
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)


def main():
    d = sp500_and_vix()
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    r = np.log(d.SPX).diff()
    new, old = d.loc["1990":].dropna(subset=["VIX"]), d.loc[:"1989"]
    p, x = table(new.SPX, 0.85 * new.VIX / 100)
    tab = summary(p, x)
    tab.round(3).to_csv(out / "rules_1990_2026.csv")
    past = (r.rolling(63).std() * math.sqrt(YEAR)).loc[:"1989"]
    p0, x0 = table(old.SPX, past, 0.0)      # no costs: the future did not exist
    tab0 = summary(p0, x0)
    tab0.round(3).to_csv(out / "rules_1950_1989.csv")
    diff = p["every 5 days"] - p["every day"]
    res = {"trades": len(p), "first": str(p.index[0].date()), "last": str(p.index[-1].date()),
           "halves": {n: [q.mean(), *interval(q)] for n, q in (("1990-2007", diff[:"2007"]), ("2008-2026", diff["2008":]))},
           "no_crash_years": float(diff[~diff.index.year.isin([2008, 2020])].mean()),
           "by_period": {f"{a}-{b}": float((q["every 5 days"] - q["every day"]).loc[str(a):str(b)].mean()) for q, a, b in
                         ((p0, 1950, 1969), (p0, 1970, 1989), (p, 1990, 1999), (p, 2000, 2009), (p, 2010, 2019), (p, 2020, 2026))},
           "variance_ratio_5": {f"{a}-{b}": variance_ratio(r.loc[str(a):str(b)].dropna(), 5) for a, b in ((1950, 1969), (1970, 1989), (1990, 1999), (2000, 2009), (2010, 2019), (2020, 2026))},
           "start_days_positive": int(sum(diff.iloc[s::DAYS].mean() > 0 for s in range(DAYS))),
           "implied_vol_check": {k: float((lambda q: (q["every 5 days"] - q["every day"]).mean())(table(new.SPX, k * new.VIX / 100)[0])) for k in (0.75, 1.0)},
           "cost_x5": float((lambda q: (q["every 5 days"] - q["every day"]).mean())(table(new.SPX, 0.85 * new.VIX / 100, 5.0)[0])),
           "cost_zero": float((lambda q: (q["every 5 days"] - q["every day"]).mean())(table(new.SPX, 0.85 * new.VIX / 100, 0.0)[0]))}
    paths, v, level, dates = trades(new.SPX, 0.85 * new.VIX / 100)
    widths = {}
    for w in (0.05, 0.10, 0.15, 0.20, 0.30):
        pnl, paid, count = hedge(paths, v, level, w)
        g = pd.Series(pnl, dates) - p["every day"]
        widths[w] = {"minus_daily": g.mean(), "interval": interval(g).tolist(), "std": pnl.std(), "worst5": float(np.sort(pnl)[: len(pnl) // 20].mean()),
                     "hedges": count.mean(), "first_half": g[:"2007"].mean(), "second_half": g["2008":].mean()}
    pd.DataFrame(widths).T.to_csv(out / "band_widths.csv")
    res["band_widths"] = widths
    iv = 0.85 * new.VIX / 100
    pd.DataFrame({"base case": check(new.SPX, iv), "option sold at 0.75 x VIX": check(new.SPX, 0.75 * new.VIX / 100),
                  "option sold at 1.00 x VIX": check(new.SPX, new.VIX / 100), "delta uses the VIX of the day": check(new.SPX, iv, live=True),
                  "no hedging cost": check(new.SPX, iv, 0.0), "hedging cost x5": check(new.SPX, iv, 5.0),
                  "without 2008 and 2020": without(new.SPX, iv, (2008, 2020))}).T.round(2).to_csv(out / "assumptions.csv")
    base, skew, windows = skew_delta(new.SPX, iv, 0.0), {}, {}
    for name, share, rule in (("plain delta, daily", 0.0, 1), ("quarter correction, daily", 0.25, 1), ("a third of the correction, daily", 1 / 3, 1), ("half correction, daily", 0.5, 1), ("full correction, daily", 1.0, 1),
                              ("plain delta, band 0.10", 0.0, 0.10), ("full correction, band 0.10", 1.0, 0.10)):
        q, e = skew_delta(new.SPX, iv, share, rule)
        cut = lambda x, y: 100 * (np.nanstd(x) / np.nanstd(y) - 1)
        skew[name] = {"daily_std": np.std(q.to_numpy()), "expiry_std": e.std(), "mean": e.mean(), "worst5": e[e <= e.quantile(0.05)].mean(),
                      "daily_risk_change": cut(q, base[0]), "low": 100 * ratio_interval(q, base[0])[0], "high": 100 * ratio_interval(q, base[0])[1],
                      "first_half": cut(q[:"2007"], base[0][:"2007"]), "second_half": cut(q["2008":], base[0]["2008":]),
                      "expiry_risk_change": cut(e, base[1]), "e_low": 100 * ratio_interval(e, base[1])[0], "e_high": 100 * ratio_interval(e, base[1])[1]}
        w = 100 * (e.rolling(104).std() / base[1].rolling(104).std() - 1).dropna()        # as many sales in a row as in real_quotes.py
        windows[name] = {"share_above_zero": 100 * (w > 0).mean(), "p5": w.quantile(0.05), "median": w.median(), "p95": w.quantile(0.95)}
    pd.DataFrame(skew).T.round(2).to_csv(out / "skew_delta.csv")
    pd.DataFrame(windows).T.round(1).to_csv(out / "skew_windows.csv")
    b = vol_slope(new.SPX, iv).dropna()
    b.groupby(b.index.year).mean().round(3).rename("slope").rename_axis("year").to_csv(out / "vol_slope_by_year.csv")
    sale = {}
    for k in (0.75, 0.80, 0.85, 0.90, 0.95, 1.0):
        x, v2, lv, dd = trades(new.SPX, k * new.VIX / 100)
        for name, rule in (("every day", 1), ("delta band 0.10", "band")):
            g = pd.Series(hedge(x, v2, lv, rule)[0], dd)
            sale[f"{k:.2f} {name}"] = {"mean": g.mean(), "low": interval(g)[0], "high": interval(g)[1], "winning": 100 * (g > 0).mean(),
                                       "sharpe": sharpe(g)}
    pd.DataFrame(sale).T.round(2).to_csv(out / "sale_price.csv")
    (out / "results.json").write_text(json.dumps(res, indent=1))
    figure(tab, widths, r, out / "figure.png")
    pd.set_option("display.width", 200)
    print(tab.round(2).to_string(), "\n\n1950-1989\n", tab0.round(2).to_string(), "\n", json.dumps(res, indent=1))


if __name__ == "__main__":
    main()

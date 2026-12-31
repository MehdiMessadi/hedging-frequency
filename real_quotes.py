"""The same study on real S&P 500 option quotes: sold at the bid, marked at the mid, from July to December 2022.

    python real_quotes.py      downloads the free sample (about 250 MB) and writes results/real_quotes.md

Source: HistoricalData.net, free sample. Its licence allows research and published results with credit, and forbids sharing the files:
they stay in data/private/, which git ignores. If the download fails, get us_options_sample_2022H2.zip from
https://historicaldata.net/samples.html and put it there.
"""
import math
import re
import sys
import urllib.request
import zipfile
from pathlib import Path
from urllib.parse import urljoin

import numpy as np
import pandas as pd

from pricing import HALF_TICK, YEAR, sp500_and_vix, straddle, vol_slope

ROOT = Path(__file__).resolve().parent
PAGE, NAME = "https://historicaldata.net/samples.html", "us_options_sample_2022H2.zip"
PRIVATE = ROOT / "data" / "private"
COLS = ["underlying", "expiration", "type", "strike", "quote_date", "bid", "ask", "underlying_close", "settlement_time"]
TARGET, NEAREST, FARTHEST = 30, 26, 35         # calendar days to expiry when sold
HEDGES = {"plain delta, daily": (0.0, "daily"), "plain delta, weekly": (0.0, "weekly"), "plain delta, band 0.10": (0.0, "band"),
          "quarter correction, daily": (0.25, "daily"), "a third of the correction, daily": (1 / 3, "daily"),
          "a third of the correction, band 0.10": (1 / 3, "band"),
          "half correction, daily": (0.5, "daily"), "full correction, daily": (1.0, "daily"), "full correction, band 0.10": (1.0, "band")}


def download():
    path = PRIVATE / NAME
    if path.exists():
        return path
    PRIVATE.mkdir(parents=True, exist_ok=True)
    get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "python-urllib"}), timeout=60)
    try:
        with get(PAGE) as r:
            links = [x for x in re.findall(r'href="([^"]+)"', r.read().decode("utf-8")) if x.split("?")[0].endswith(NAME)]
        if not links:
            raise OSError(f"{NAME} is no longer listed")
        print("downloading about 250 MB from historicaldata.net ...")
        tmp = path.with_suffix(".part")
        with get(urljoin(PAGE, links[0])) as r, tmp.open("wb") as f:
            while block := r.read(1 << 20):
                f.write(block)
        if not zipfile.is_zipfile(tmp):
            raise OSError("the server did not send a zip file")
        tmp.replace(path)
    except OSError as e:
        raise SystemExit(f"Download failed: {e}\nGet {NAME} from {PAGE} by hand and put it in {PRIVATE}")
    return path


def read_quotes(path):
    """S&P 500 options settled at the close (SPXW), at most 40 days to expiry, plus 5 to 18 months for the interest rate."""
    out = []
    with zipfile.ZipFile(path) as z:
        names = sorted(n for n in z.namelist() if n.lower().endswith(".csv") and re.search(r"20\d\d-?\d\d-?\d\d", Path(n).name))
        if not names:
            raise SystemExit(f"No daily CSV file found in {path}")
        for i, n in enumerate(names, 1):
            with z.open(n) as f:
                for d in pd.read_csv(f, usecols=COLS, dtype={"settlement_time": str, "underlying": str, "type": str}, chunksize=400_000):
                    d = d[d.underlying.isin(["SPX", "SPXW"])]
                    if d.empty:
                        continue
                    pm = (d.settlement_time.str.upper() == "PM") | (d.settlement_time.isna() & (d.underlying == "SPXW"))
                    d = d[pm & (d.bid > 0) & (d.ask > d.bid)].copy()
                    d["day"] = pd.to_datetime(d.quote_date.astype(str).str[:10])
                    d["expiry"] = pd.to_datetime(d.expiration.astype(str).str[:10])
                    left = (d.expiry - d.day).dt.days
                    d["type"] = d.type.str[0].str.lower()
                    out.append(d.loc[(left >= 0) & ((left <= 40) | left.between(150, 550)), ["day", "expiry", "type", "strike", "bid", "ask", "underlying_close"]])
            if i % 20 == 0 or i == len(names):
                print(f"  read {i}/{len(names)} days")
    d = pd.concat(out)
    both = d.pivot_table(index=["day", "expiry", "strike"], columns="type", values=["bid", "ask"]).dropna()
    both.columns = [f"{t}_{v}" for v, t in both.columns]
    close = d.groupby("day").underlying_close.median()
    return both.reset_index(), close


def forwards(q, close):
    """Forward and discount factor per day and expiry. The rate comes from put-call parity on 5 to 18 month options, the forward from each expiry."""
    q = q.assign(gap=(q.c_bid + q.c_ask - q.p_bid - q.p_ask) / 2, width=q.c_ask - q.c_bid + q.p_ask - q.p_bid, spot=q.day.map(close), left=(q.expiry - q.day).dt.days)
    q = q[(q.strike / q.spot - 1).abs() < 0.15]
    rate = {}
    for day, g in q[q.left >= 150].groupby("day"):
        r = [-math.log(-np.polyfit(h.strike - h.spot, h.gap, 1, w=1 / h.width)[0]) * 365 / t for t, h in g.groupby("left") if len(h) >= 8]
        if r:
            rate[day] = float(np.median(r))
    rate = pd.Series(rate).reindex(sorted(q.day.unique())).ffill().bfill()
    if rate.isna().any() or not rate.between(-0.02, 0.10).all():
        raise SystemExit("The interest rate implied by the options is not plausible: check the file.")
    near = q[(q.left <= 40) & ((q.strike / q.spot - 1).abs() < 0.03)].copy()
    near["df"] = np.exp(-near.day.map(rate) * near.left / 365)
    near["f"] = near.strike + near.gap / near.df
    f = near.groupby(["day", "expiry"]).agg(forward=("f", "median"), df=("df", "first"), n=("f", "size"))
    return f[f.n >= 4]


def straddle_vol(price, f, k, t):
    """Implied vol of a straddle, undiscounted price. Bisection, since the price rises with vol."""
    lo, hi = 0.01, 3.0
    if not straddle(np.array([f / k]), lo, t)[0][0] * k < price < straddle(np.array([f / k]), hi, t)[0][0] * k:
        return float("nan")
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if straddle(np.array([f / k]), mid, t)[0][0] * k < price else (lo, mid)
    return (lo + hi) / 2


def build_trades(q, close, fwd):
    """One straddle sold each day: expiry nearest 30 days, strike nearest the forward. Follows the same two options to expiry."""
    days = close.index
    book = {k: g.set_index("strike") for k, g in q.groupby(["day", "expiry"])}
    out, dropped = [], 0
    for day in days:
        ex = [e for d, e in fwd.index[fwd.index.get_loc(day)] if NEAREST <= (e - day).days <= FARTHEST and e in close.index] if day in fwd.index.levels[0] else []
        if not ex:
            continue
        e = min(ex, key=lambda x: abs((x - day).days - TARGET))
        chain, f0 = book[day, e], fwd.loc[(day, e), "forward"]
        k = min(chain.index, key=lambda x: abs(x - f0))
        path, missing = [], 0
        for d in days[(days >= day) & (days < e)]:
            sessions = int(((days > d) & (days <= e)).sum())
            if (d, e) not in fwd.index or (d, e) not in book or k not in book[d, e].index:
                missing += 1
                continue
            o, (f, df) = book[d, e].loc[k], fwd.loc[(d, e), ["forward", "df"]]
            mid = (o.c_bid + o.c_ask + o.p_bid + o.p_ask) / 2
            path.append((d, sessions, f, df, mid, o.c_bid + o.p_bid, straddle_vol(mid / df, f, k, sessions / YEAR)))
        p = pd.DataFrame(path, columns=["day", "left", "f", "df", "mid", "bid", "iv"])
        if missing > 2 or p.empty or p.day[0] != day or not np.isfinite(p.iv[0]):
            dropped += 1
            continue
        p["iv"] = p.iv.ffill()
        out.append({"sold": day, "expiry": e, "strike": k, "path": p, "end": float(close[e])})
    return out, dropped


def play(tr, slope, share, rule, model_vol=None):
    """Daily P&L of one short straddle in % of the mid premium. First value includes selling at the bid.

    model_vol: if given, prices and deltas come from this vol instead of the quotes, which is what the first study does.
    """
    p, k = tr["path"], tr["strike"]
    f, iv = p.f.to_numpy(), p.iv.to_numpy() if model_vol is None else model_vol.reindex(p.day).to_numpy()
    price = p.mid.to_numpy() if model_vol is None else np.array([straddle(np.array([a / k]), v, n / YEAR)[0][0] * k for a, v, n in zip(f, iv, p.left)])
    premium, held, pnl, trades = price[0], 0.0, [], 0
    for i in range(len(p)):
        t = p.left[i] / YEAR
        _, delta, gamma = (float(x[0]) for x in straddle(np.array([f[i] / k]), iv[i], t))
        vega = gamma * (f[i] / k) ** 2 * iv[i] * t                    # per 1 of vol, in units of strike
        target = delta + share * vega * slope[p.day[i]] / (f[i] / k)
        go = {"daily": True, "weekly": i % 5 == 0, "band": abs(target - held) > 0.10}[rule]
        new = target if go else held
        fee, trades, held = HALF_TICK * abs(new - held), trades + (new != held), new
        last = i == len(p) - 1
        nxt, value = (tr["end"], abs(tr["end"] - k)) if last else (f[i + 1], price[i + 1])
        pnl.append(price[i] - value + held * (nxt - f[i]) - fee - (HALF_TICK * abs(held) if last else 0))
    if model_vol is None:
        pnl[0] -= p.mid[0] - p.bid[0]
    return 100 * np.array(pnl) / premium, trades


def vol_moves(q, close, fwd, trades, spx):
    """Why VIX misleads: at-the-money vol moves with the index, the vol of a given option does not have to.

    Returns the slopes on the index return of (1) one-month at-the-money vol, (2) the smile by log strike, (3) the vol of each option followed, and the two daily series.
    """
    days, rows = close.index, []
    chains = {k: g.set_index("strike") for k, g in q.groupby(["day", "expiry"])}
    for d in days:
        ex = [e for x, e in fwd.index[fwd.index.get_loc(d)] if 24 <= (e - d).days <= 37 and e in days] if d in fwd.index.levels[0] else []
        if not ex:
            continue
        e = min(ex, key=lambda x: abs((x - d).days - TARGET))
        g, (f, df), n = chains[d, e], fwd.loc[(d, e), ["forward", "df"]], int(((days > d) & (days <= e)).sum())
        v = []
        for m in (0.975, 1.0, 1.025):
            o, k = g.loc[min(g.index, key=lambda x: abs(x - f * m))], min(g.index, key=lambda x: abs(x - f * m))
            v.append(straddle_vol((o.c_bid + o.c_ask + o.p_bid + o.p_ask) / 2 / df, f, k, n / YEAR))
        rows.append((d, *v))
    a = pd.DataFrame(rows, columns=["day", "low", "atm", "high"]).set_index("day")
    atm = pd.DataFrame({"r": np.log(spx).diff().reindex(a.index), "dv": a.atm.diff()}).dropna()
    own = pd.concat([pd.DataFrame({"r": np.log(t["path"].f).diff(), "dv": t["path"].iv.diff(), "day": t["path"].day})[t["path"].left >= 5] for t in trades]).dropna()
    line = lambda x: float(np.polyfit(x.r, x.dv, 1)[0])
    return line(atm), float(((a.high - a.low) / math.log(1.025 / 0.975)).mean()), line(own), atm, own


def slope_interval(own, n=2000):
    """95% interval of the slope for a fixed strike. Whole days are drawn: the options of one day share the same index move."""
    d = own.assign(rr=own.r**2, rv=own.r * own.dv).groupby("day").agg(n=("r", "size"), r=("r", "sum"), v=("dv", "sum"), rr=("rr", "sum"), rv=("rv", "sum")).to_numpy()
    k, r, v, rr, rv = d[np.random.default_rng(0).integers(0, len(d), (n, len(d)))].sum(1).T
    return np.percentile((rv - r * v / k) / (rr - r**2 / k), [2.5, 97.5])


def figure(atm, own, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(10, 4), sharex=True, sharey=True)
    for a, d, c, t in ((ax[0], atm, "#f47230", "At-the-money vol, what VIX follows"), (ax[1], own, "#257de0", "Vol of the option you actually sold")):
        a.scatter(100 * d.r, 100 * d.dv, s=9, color=c, alpha=0.5, lw=0)
        b = np.polyfit(d.r, d.dv, 1)
        x = np.array([-0.045, 0.055])
        a.plot(100 * x, 100 * np.polyval(b, x), color="#222222", lw=1.4)
        a.set_title(f"{t}: slope {b[0]:.2f}", loc="left", fontsize=10)
        a.set_xlabel("Index return in the day, %")
        a.spines[["top", "right"]].set_visible(False)
    ax[0].set_ylim(-6, 6)
    ax[0].set_ylabel("Change in implied vol, points")
    fig.tight_layout()
    fig.savefig(path, dpi=150)


def study(q, close, market):
    fwd = forwards(q, close)
    trades, dropped = build_trades(q, close, fwd)
    if len(trades) < 20:
        raise SystemExit(f"Only {len(trades)} usable straddles: check the file.")
    vix = market.VIX / 100
    slope = vol_slope(market.SPX, 0.85 * vix).ffill()
    first = pd.DataFrame([{"sold": t["sold"], "iv": t["path"].iv[0], "vix": vix.get(t["sold"], np.nan), "cost": (t["path"].mid[0] - t["path"].bid[0]) / t["path"].mid[0]} for t in trades]).set_index("sold")
    rows, total, model_vol = {}, {}, (0.85 * vix).ffill()
    for name, (share, rule) in HEDGES.items():
        runs = [play(t, slope, share, rule) for t in trades]
        total[name] = pd.Series([r[0].sum() for r in runs], first.index)
        daily = np.concatenate([np.r_[r[0][0] + 100 * c, r[0][1:]] for r, c in zip(runs, first.cost)])       # spread paid at the sale left out of daily risk
        rows[name] = {"mean": total[name].mean(), "daily risk": daily.std(), "risk at expiry": total[name].std(), "worst": total[name].min(), "hedge trades": np.mean([r[1] for r in runs])}
        model = [play(t, slope, share, rule, model_vol)[0] for t in trades]                                  # same dates, same hedge, option priced with VIX
        rows[name] |= {"model daily risk": np.concatenate(model).std(), "model risk at expiry": np.std([m.sum() for m in model], ddof=1)}
    ratio = (first.iv / first.vix).median()
    fixed = pd.Series([play(t, slope, 0.0, "daily", model_vol)[0].sum() for t in trades], first.index)
    # how much the vol of a FIXED strike moves, against what VIX says
    move = pd.concat([pd.DataFrame({"r": np.log(t["path"].f).diff(), "dv": t["path"].iv.diff(), "day": t["path"].day})[t["path"].left >= 5] for t in trades]).dropna()
    move["x"] = move.r * move.day.map(slope)
    share = float((move.x * move.dv).sum() / (move.x**2).sum())
    info = {"straddles": len(trades), "dropped": dropped, "first": first.index[0], "last": first.index[-1],
            "ratio": ratio, "ratio_low": (first.iv / first.vix).min(), "ratio_high": (first.iv / first.vix).max(),
            "half_spread_vol": 100 * (first.cost * first.iv).median(), "half_spread_pct": 100 * first.cost.median(),
            "model_corr": np.corrcoef(fixed, total["plain delta, daily"])[0, 1], "model_mean": fixed.mean(), "share": share,
            "independent": len(trades) / 21}
    info["atm_slope"], info["smile"], info["own_slope"], info["atm"], info["own"] = vol_moves(q, close, fwd, trades, market.SPX)
    info["own_low"], info["own_high"] = slope_interval(info["own"])
    return pd.DataFrame(rows).T, info, first


def report(tab, i):
    b = tab.loc["plain delta, daily"]
    L = ["# Check on real option quotes", "",
         f"{i['straddles']} one-month S&P 500 straddles sold at the **bid**, one a day from {i['first']:%d %B %Y} to {i['last']:%d %B %Y}, marked at the mid. "
         f"{i['dropped']} left out for missing quotes. They overlap: about {i['independent']:.0f} independent months, so this checks the model and does not prove a strategy.", "",
         "| Assumption of the first study | Real quotes |", "|---|---|",
         f"| Option sold at 0.85 x VIX | {i['ratio']:.2f} x VIX in the median, from {i['ratio_low']:.2f} to {i['ratio_high']:.2f} |",
         f"| No cost on the option | {i['half_spread_vol']:.2f} vol point, or {i['half_spread_pct']:.1f}% of the premium |",
         f"| Option marked with VIX | P&L of the model and of the quotes: correlation {i['model_corr']:.2f}, average {i['model_mean']:.1f}% against {b['mean']:.1f}% of the premium |",
         f"| Vol moves as much as VIX says | The vol of a fixed strike moves {i['share']:.2f} times as much |", "",
         "| Hedge | Average P&L | Daily risk | Change | Risk at expiry | Change | Worst | Hedge trades |", "|---|---|---|---|---|---|---|---|"]
    for n, r in tab.iterrows():
        d, e = (100 * (r[c] / b[c] - 1) for c in ("daily risk", "risk at expiry"))
        L.append(f"| {n} | {r['mean']:.1f} | {r['daily risk']:.1f} | {d:+.0f}% | {r['risk at expiry']:.1f} | {e:+.0f}% | {r['worst']:.0f} | {r['hedge trades']:.0f} |")
    L += ["", "The same trades on the same dates, with the option priced at 0.85 x VIX as in the first study. The result at expiry depends on the path of the index, not on the marks.", "",
          "| Hedge | Daily risk, quotes | Daily risk, model | Risk at expiry, quotes | Risk at expiry, model |", "|---|---|---|---|---|"]
    for n, r in tab.iterrows():
        L.append(f"| {n} | " + " | ".join(f"{100 * (r[c] / b[c] - 1):+.0f}%" for c in ("daily risk", "model daily risk", "risk at expiry", "model risk at expiry")) + " |")
    L += ["", "| Change in vol per unit of index return | |", "|---|---|", f"| One-month at-the-money vol | {i['atm_slope']:.2f} |",
          f"| Smile: vol by log strike | {i['smile']:.2f} |", f"| Vol of the option sold, fixed strike | {i['own_slope']:.2f}, interval {i['own_low']:.2f} to {i['own_high']:.2f} |"]
    L += ["", "In % of the premium at the mid. Option quotes: [HistoricalData.net](https://historicaldata.net), free sample."]
    return "\n".join(L)


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else download()
    market = sp500_and_vix()
    q, close = read_quotes(path)
    tab, info, _ = study(q, close, market)
    text = report(tab, info)
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "real_quotes.md").write_text(text + "\n", encoding="utf-8")
    figure(info["atm"], info["own"], ROOT / "results" / "vol_moves.png")
    print("\n" + text)


if __name__ == "__main__":
    main()

"""Pricing of a straddle, slope of vol on the index, and intervals: what every script uses."""
import math

import numpy as np
import pandas as pd

import market_data

DAYS, YEAR = 21, 252
HALF_TICK = 0.125            # index points: half of the 0.25 tick of the E-mini future
RISK_AVERSION = 1.0          # Whalley-Wilmott, per premium of loss


def cdf(x):
    """Normal distribution (Abramowitz-Stegun 26.2.17, error below 1e-7)."""
    t = 1 / (1 + 0.2316419 * np.abs(x))
    p = np.exp(-x * x / 2) / math.sqrt(2 * math.pi) * t * (0.319381530 + t * (-0.356563782 + t * (1.781477937 + t * (-1.821255978 + t * 1.330274429))))
    return np.where(x > 0, 1 - p, p)


def straddle(s, vol, t):
    """Price, delta and gamma of a straddle struck at 1 on a future (no rate)."""
    q = vol * np.sqrt(t)
    d = np.log(s) / q + q / 2
    n1 = cdf(d)
    return 2 * (s * n1 - cdf(d - q)) - s + 1, 2 * n1 - 1, 2 * np.exp(-d * d / 2) / math.sqrt(2 * math.pi) / (s * q)


def interval(x, n=5000, block=63, seed=0):
    """95% interval of the mean of daily overlapping trades, resampling three-month blocks."""
    x, rng = np.asarray(x), np.random.default_rng(seed)
    c = np.r_[0, np.cumsum(np.r_[x, x[:block]])]
    s = rng.integers(0, len(x), (n, math.ceil(len(x) / block)))
    return np.percentile((c[s + block] - c[s]).sum(1) / (s.shape[1] * block), [2.5, 97.5])


def vol_slope(price, vol, window=504):
    """Slope of the daily change in implied vol on the index log return, on past data only."""
    d = pd.DataFrame({"r": np.log(price).diff(), "v": vol.diff()}).dropna()          # a vol index can miss a day
    return (d.r.rolling(window).cov(d.v) / d.r.rolling(window).var()).reindex(price.index).ffill()


def sp500_and_vix():
    return pd.DataFrame({"SPX": market_data.load("SPX").loc["1949-12-01":]}).join(market_data.load("VIX").rename("VIX"))

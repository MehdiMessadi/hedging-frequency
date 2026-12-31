"""Public daily series, downloaded once into data/ (not published with the code).

Yahoo Finance: closes of indices and funds, VIX, the Cboe PUT index, the S&P 500 with dividends, the 13-week bill rate,
the dividends of SPY, QQQ and IWM.
FRED: the other Cboe vol indices. Yahoo no longer has VXO and RVX.
"""
import json
import time
import urllib.request
from pathlib import Path

import pandas as pd

DIR = Path(__file__).resolve().parent / "data"
YAHOO = {"SPX": "%5EGSPC", "NDX": "%5ENDX", "RUT": "%5ERUT", "DJI": "%5EDJI", "GLD": "GLD", "USO": "USO", "VIX": "%5EVIX", "PUT": "%5EPUT",
         "SPXTR": "%5ESP500TR", "BILL": "%5EIRX"}
FRED = ("VXN", "RVX", "VXD", "GVZ", "OVX", "VXO")


def yahoo(name):
    """Closes adjusted for splits, not for dividends."""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{YAHOO[name]}?period1=-700000000&period2={int(time.time())}&interval=1d"
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as f:
        d = json.load(f)["chart"]["result"][0]
    day = pd.to_datetime(d["timestamp"], unit="s", utc=True).tz_convert(d["meta"]["exchangeTimezoneName"]).tz_localize(None).normalize()
    return pd.Series(d["indicators"]["quote"][0]["close"], day, dtype=float)


def fred(name):
    return pd.read_csv(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={name}CLS", index_col=0, parse_dates=True, na_values=".").iloc[:, 0].astype(float)


def yahoo_dividends(fund):
    """Dividends of a fund by ex-date."""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{fund}?period1=1100000000&period2={int(time.time())}&interval=1d&events=div"
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as f:
        d = json.load(f)["chart"]["result"][0]["events"]["dividends"].values()
    day = pd.to_datetime([x["date"] for x in d], unit="s", utc=True).tz_convert("America/New_York").tz_localize(None).normalize()
    return pd.Series([x["amount"] for x in d], day, dtype=float)


def load(name):
    """Daily series by name. "SPY dividends" gives the dividends of SPY."""
    path = DIR / f"{name}.csv"
    if not path.exists():
        DIR.mkdir(exist_ok=True)
        x = yahoo_dividends(name.split()[0]) if name.endswith("dividends") else (fred if name in FRED else yahoo)(name).dropna()
        x[~x.index.duplicated(keep="last")].sort_index().rename_axis("date").rename("close").to_csv(path)
    return pd.read_csv(path, index_col=0, parse_dates=True)["close"]

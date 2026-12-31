# First study: option prices computed from VIX, 1990-2026

**This is not the study.** The answer is in the [main page](../README.md), on real quotes from 2008 to 2025. This folder keeps the first version, because the 0.10 band and the limit of 1.05 were chosen here.

Option prices are Black-Scholes at 0.85 x VIX: 9,295 straddles, one sold at every close from January 1990 to November 2026. It covers what the quotes do not: 1990 to 2007, the Dow Jones, gold and oil.

## Can the model be trusted?

It was run on the same sales as the quotes: same dates, same options, only the vol comes from VIX. Risk at expiry against daily hedging:

| Rule | SPY, quotes | SPY, model | QQQ, quotes | QQQ, model | IWM, quotes | IWM, model |
|---|---|---|---|---|---|---|
| Delta band 0.10 | 1.009 | 1.011 | 1.009 | 1.014 | 1.014 | 1.015 |
| Every 2 days | 1.247 | 1.200 | 1.194 | 1.171 | 1.231 | 1.203 |
| Every 5 days | 1.640 | 1.535 | 1.619 | 1.532 | 1.685 | 1.606 |
| Whalley-Wilmott | 1.085 | 1.063 | 1.031 | 1.018 | 1.055 | 1.036 |

**Yes for the band:** the gap is at most 0.006 on the three funds, for a limit of 0.02 set before looking. The model is a little too kind to the other rules, so it does not flatter the band by comparison.

**No for the skew.** Change in risk against the plain delta:

| Share of the VIX slope | Daily, SPY quotes | Daily, model, same sales | Daily, model 1992-2026 | Expiry, SPY quotes | Expiry, model, same sales | Expiry, model 1992-2026 | Daily, index quotes 2022 | Expiry, index quotes 2022 | Expiry, model on the 2022 dates |
|---|---|---|---|---|---|---|---|---|---|
| A quarter | -5% | -8% | -8% | -8% | -8% | -6% | +3% | -9% | -10% |
| A third | -7% | -11% | -10% | -10% | -10% | -8% | +5% | -9% | -11% |
| Half | -8% | -16% | -14% | -13% | -13% | -10% | +10% | -3% | -8% |
| All of it | -5% | -24% | -20% | -14% | -17% | -12% | +31% | +41% | +26% |

The model says that the full correction cuts daily risk by a quarter. On the same sales, the quotes say 5%, and the interval includes zero. The model marks the option with VIX, the very number the correction hedges. Risk at expiry does not depend on the marks, and there the two are close.

**The level of prices.** Is 0.85 x VIX the right price? Three sources:

- **The quotes on SPY,** from the main study.
- **VXO,** the first version of VIX: at-the-money vols on the S&P 100, every day until 2021. A trading-day conversion inflates it, removed by multiplying by the square root of 22/30 (Carr and Wu, 2006).
- **PUT,** the Cboe index that sells a one-month at-the-money put on the S&P 500 every month. Its return gives back the price of the put. The daily file published by Yahoo has errors (+35% on 13 March 2020, while the S&P 500 gains 9%). The average is the same without the three months they touch, but this source is the weakest.

| At-the-money vol / VIX | Whole period | Until 2009 | Since 2010 |
|---|---|---|---|
| **Quotes on SPY, 2008-2025** | 0.84 | 0.92 | 0.84 |
| VXO, 1990-2021 | 0.86 | 0.88 | 0.82 |
| PUT, 1996-2026 | 0.87 | 0.90 | 0.84 |

**0.85 is right on average, too low before 2010.** It hides large changes from year to year: 0.76 in 2021, 0.89 in 2022.
With the vol of VXO in place of 0.85 x VIX, the band gives a risk ratio of 1.002 (interval 0.992 to 1.014): the hedging result does not rest on this assumption.

## The S&P 500 since 1990

**Before the quotes, 1990 to 2007, the band also holds:** ratio 1.014 (interval 0.999 to 1.028), 10 trades instead of 21. Hedging every 2 days gives 1.14.

The whole period, in % of the premium received, after costs:

| Rule | Average against daily | Interval | Standard deviation | Worst 5% | Hedge trades |
|---|---|---|---|---|---|
| Every day | 0 | | 27.8 | -70 | 21 |
| Every 2 days | 0.51 | -0.34 to 1.42 | 31.9 | -81 | 11 |
| **Every 5 days (main test)** | 1.81 | -0.07 to 3.70 | 42.4 | -110 | 5 |
| Every 10 days | 4.53 | 1.96 to 7.06 | 51.8 | -134 | 3 |
| **Delta band 0.10** | 0.33 | 0.10 to 0.56 | **28.0** | **-70** | **10** |
| Whalley-Wilmott band | 0.61 | -0.26 to 1.52 | 30.0 | -71 | 12 |
| Never | 4.98 | 0.88 to 8.88 | 70.0 | -175 | 1 |

![Risk against number of trades, and the zigzag](results/figure.png)

**The weekly rule failed its test.** It earns 1.8% more on average, but the interval includes zero. Since 2000 the index zigzags: a seller who hedges daily sells after each fall and buys back after each rebound, one who waits skips part of that.
Before 1990 the index trended from day to day, and weekly hedging cost 15% of the premium. Nothing says which regime comes next.

**The real quotes do not confirm these average gains.** On SPY from 2008, hedging every 5 days earns 0.4% less than daily hedging instead of 1.8% more, and the band the same (0.0%, interval -0.3 to 0.4) instead of 0.3% more. What the model and the quotes agree on is risk.

The profit of selling depends on the vol assumed, far more than on the hedging rule:

| Option sold at | Average P&L with the 0.10 band, % of premium | Interval | Sharpe |
|---|---|---|---|
| Vol of VXO, 1990-2021 | 8.4 | 5.7 to 10.9 | 1.05 |
| Vol of VXO, 2010-2021 | 3.3 | -1.3 to 7.6 | 0.37 |
| 0.75 x VIX, 1990-2026 | -5.6 | -8.4 to -2.9 | -0.64 |
| 0.80 x VIX, 1990-2026 | 1.1 | -1.6 to 3.7 | 0.12 |
| 0.85 x VIX, 1990-2026 | 7.0 | 4.4 to 9.5 | 0.88 |
| 0.90 x VIX, 1990-2026 | 12.3 | 9.8 to 14.6 | 1.62 |

Selling paid well before 2010. Since then the gain is small and not clear, with the model (3.3%) as with the quotes of the main study (2.1%).

## Other markets

The band was one rule among seven in the first study, not the favourite. A rule picked after the fact has to be tested again on other data. This was done with the model on five markets, before the quotes were found. Same limit, 1.05 at the top of the interval. The first two were chosen as the test before looking.

| Market | Period | Risk ratio | Interval | Trades, band / daily | Every 2 days | Passes |
|---|---|---|---|---|---|---|
| **Nasdaq 100 (main)** | 2001-2026 | 1.003 | 0.991 to 1.016 | 10.1 / 21 | 1.14 | Yes |
| **Russell 2000 (main)** | 2004-2026 | 1.012 | 1.000 to 1.027 | 10.5 / 21 | 1.20 | Yes |
| Dow Jones | 1997-2026 | 1.008 | 0.997 to 1.018 | 9.9 / 21 | 1.17 | Yes |
| Gold | 2008-2026 | 0.997 | 0.984 to 1.013 | 9.6 / 21 | 1.19 | Yes |
| Oil | 2007-2026 | 1.020 | 1.004 to 1.035 | 10.1 / 21 | 1.19 | Yes |

The three US indices move together (correlation with the S&P 500 of 0.89 to 0.96), so they are not three separate proofs. Gold (0.07) and oil (0.33) are the more independent ones.

Dow Jones, gold and oil have no real quotes here, so they rest on the model alone.

**The average gain does not follow.** With the model it is clear on the S&P 500 (0.33) and the Russell 2000 (0.40, interval 0.06 to 0.73) only, and slightly negative on oil. On real quotes it is clear on none of the three funds.

![Risk against daily hedging on each market, and at-the-money vol against VIX](results/robustness.png)

## Notes

- Costs: half a tick of the future, 0.125 point on the S&P 500 and Nasdaq 100, 0.05 on the Russell 2000, 0.5 on the Dow Jones. One basis point of the price for gold and oil, followed through their funds GLD and USO.
- The average gain of the band depends on costs: 0.20 with no cost (interval -0.04 to 0.43), 0.86 with costs x5.
- Before 1990 there is no VIX. Past volatility is used, without costs. The index then contained shares that traded late, which exaggerates the trend. Those years explain the mechanism, they are not a result.

```
python first_study/hedging.py
python first_study/robustness.py
```

Carr, P. and Wu, L. (2006). A tale of two indices. *Journal of Derivatives*.

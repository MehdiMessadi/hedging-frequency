# Check on real option quotes

104 one-month S&P 500 straddles sold at the **bid**, one a day from 01 July 2022 to 02 December 2022, marked at the mid. 4 left out for missing quotes. They overlap: about 5 independent months, so this checks the model and does not prove a strategy.

| Assumption of the first study | Real quotes |
|---|---|
| Option sold at 0.85 x VIX | 0.90 x VIX in the median, from 0.85 to 0.97 |
| No cost on the option | 0.07 vol point, or 0.3% of the premium |
| Option marked with VIX | P&L of the model and of the quotes: correlation 0.91, average -16.2% against -9.1% of the premium |
| Vol moves as much as VIX says | The vol of a fixed strike moves -0.00 times as much |

| Hedge | Average P&L | Daily risk | Change | Risk at expiry | Change | Worst | Hedge trades |
|---|---|---|---|---|---|---|---|
| plain delta, daily | -9.1 | 6.0 | +0% | 14.0 | +0% | -46 | 20 |
| plain delta, weekly | -2.5 | 7.4 | +23% | 28.7 | +105% | -89 | 5 |
| plain delta, band 0.10 | -7.3 | 6.0 | +1% | 15.6 | +11% | -51 | 10 |
| quarter correction, daily | -9.4 | 6.2 | +3% | 12.7 | -9% | -39 | 20 |
| a third of the correction, daily | -9.5 | 6.3 | +5% | 12.8 | -9% | -37 | 20 |
| a third of the correction, band 0.10 | -7.6 | 6.2 | +4% | 14.8 | +6% | -50 | 10 |
| half correction, daily | -9.8 | 6.6 | +10% | 13.6 | -3% | -36 | 20 |
| full correction, daily | -10.4 | 7.9 | +31% | 19.8 | +41% | -50 | 20 |
| full correction, band 0.10 | -8.6 | 7.8 | +30% | 19.5 | +39% | -50 | 11 |

The same trades on the same dates, with the option priced at 0.85 x VIX as in the first study. The result at expiry depends on the path of the index, not on the marks.

| Hedge | Daily risk, quotes | Daily risk, model | Risk at expiry, quotes | Risk at expiry, model |
|---|---|---|---|---|
| plain delta, daily | +0% | +0% | +0% | +0% |
| plain delta, weekly | +23% | +18% | +105% | +87% |
| plain delta, band 0.10 | +1% | +2% | +11% | +9% |
| quarter correction, daily | +3% | -2% | -9% | -10% |
| a third of the correction, daily | +5% | -2% | -9% | -11% |
| a third of the correction, band 0.10 | +4% | -1% | +6% | -0% |
| half correction, daily | +10% | -1% | -3% | -8% |
| full correction, daily | +31% | +10% | +41% | +26% |
| full correction, band 0.10 | +30% | +10% | +39% | +25% |

| Change in vol per unit of index return | |
|---|---|
| One-month at-the-money vol | -0.55 |
| Smile: vol by log strike | -0.59 |
| Vol of the option sold, fixed strike | 0.00, interval -0.10 to 0.10 |

In % of the premium at the mid. Option quotes: [HistoricalData.net](https://historicaldata.net), free sample.

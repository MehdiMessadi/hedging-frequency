# How often should an option seller hedge?

Mehdi Messadi

A trader sells a one-month straddle on the S&P 500: the premium is earned at once, and the loss is large if the index moves a lot. To limit the risk, the trader sells or buys futures
against the delta. **Every day, every week, or only when it is needed?**

**One period, one kind of evidence: January 2008 to November 2025, with real option quotes.** 3,682 straddles on SPY, the S&P 500 fund, sold at the bid, crashes of 2008 and 2020 included. The funds on the Nasdaq 100 (QQQ, from April 2011) and the Russell 2000 (IWM) are a second look.
Six months of quotes on S&P 500 index options (July to December 2022), from another source, check the first one. The quotes on the funds come from the "Historic Options Dataset" of P. Dubach, see [Data](#data).

## Answer: watch the delta, not the calendar

**Hedge when the delta is more than 0.10 off target. On real quotes the risk is 1% higher than with daily hedging, for 9 hedge trades instead of 19.**

- **It passed the test written in advance** on SPY: at most 5% more risk, at the top of the 95% interval. It also holds on QQQ and IWM.
- **The calendar does worse for the same effort.** Hedging every 2 days takes 10 trades and adds 25% of risk. Once a week adds 64%.
- **Its weak point is a crash like March 2020.** The straddle sold on 19 February 2020 lost 125% of its premium with the band, and 77% with daily hedging.
- **Correct the delta for the skew, but only by a third of what VIX suggests.** It lowers daily risk by 7% and risk at expiry by 10%. It costs 1.2% of the premium on average.
- **It is not a way to make more money.** The band earns the same as daily hedging. And selling options at the real bid earned 2.1% of the premium on average, with an interval that includes zero.

![Real quotes: risk against number of trades, and the three funds](results/real_rules.png)

One straddle is sold at each close when an expiry lies 26 to 35 days away, at the bid. It is marked at the mid every day and held to expiry, or until one of its options should be exercised (see [Method](#method)). In % of the premium received, after costs.

## 1. The rules

| Rule, SPY 2008-2025 | Average | Interval | Risk at expiry | Daily risk | Worst 5% | Worst | Hedge trades | Futures traded |
|---|---|---|---|---|---|---|---|---|
| Every day | 2.0 | -2.0 to 5.8 | 29.4 | 6.9 | -83 | -300 | 19 | 3.2 |
| Every 2 days | 1.9 | -3.0 to 6.3 | 36.6 | 8.6 | -106 | -493 | 10 | 2.5 |
| Every 5 days | 1.6 | -4.5 to 7.2 | 48.2 | 11.5 | -146 | -562 | 4 | 1.8 |
| Every 10 days | 1.5 | -5.7 to 7.9 | 57.2 | 14.2 | -169 | -619 | 2 | 1.3 |
| **Delta band 0.10 (main test)** | 2.1 | -2.1 to 5.8 | **29.7** | **7.0** | -85 | -302 | **9** | 2.9 |
| Whalley-Wilmott band | 2.0 | -2.6 to 6.1 | 31.9 | 7.5 | -90 | -340 | 12 | 2.2 |
| Never after the sale | 0.1 | -7.8 to 7.3 | 70.6 | 17.2 | -193 | -1038 | 1 | 0.1 |

Risk is a standard deviation. The last column is the quantity of futures traded for one straddle, closing trade included. The test, written in [PLAN.md](PLAN.md) before opening the data, asks for three things: a ratio of risk at expiry (band over daily hedging) below 1.05 at the top of its 95% interval, the same for daily risk, and at most 60% of the trades.
Why 1.05: it is a third of the extra risk of hedging every 2 days in the [first study](#where-the-rule-comes-from). Why two risks: a book is judged every evening, a trade is judged at the end.

| Fund | Straddles | Ratio at expiry | Interval | Ratio of daily risk | Interval | Trades, band / daily | Every 2 days | Passes |
|---|---|---|---|---|---|---|---|---|
| **SPY (main)** | 3,682 | 1.009 | 0.998 to 1.024 | 1.016 | 1.009 to 1.023 | 9.3 / 19 | 1.25 | Yes |
| QQQ, from 2011 | 3,352 | 1.009 | 0.997 to 1.021 | 1.016 | 1.008 to 1.024 | 9.6 / 20 | 1.19 | Yes |
| IWM | 3,669 | 1.014 | 0.999 to 1.030 | 1.023 | 1.015 to 1.031 | 9.8 / 20 | 1.23 | Yes |

QQQ starts later, so the funds are also compared on the period common to the three, from April 2011: 1.011 (0.999 to 1.027) on SPY, 1.009 (0.997 to 1.021) on QQQ, 1.014 (0.998 to 1.033) on IWM. The verdicts are the same.

**Why the band wins.** The risk of a short straddle comes from its gamma, which changes all the time. Far from the strike the delta hardly moves and hedging is useless. Near the strike and close
to expiry it moves fast and hedging is urgent. A calendar treats both cases alike. A band trades only in the second.

**Half the trades is not half the volume.** The band waits, then trades bigger. The number of futures traded falls by 11% only. The rule saves orders and attention. It saves little on costs that depend on size.
The Whalley-Wilmott band, built to save costs, trades 33% less volume than daily hedging, for 8% more risk.

**Waiting does not pay.** No rule earns clearly more than daily hedging: the interval of the difference includes zero for all of them. Hedging every 5 days gives -0.4 (-3.6 to 2.5).

**It is not better every year.** The band adds more than 5% of risk at expiry in 3 years out of 18 (2009, 2011, 2023). It beats hedging every 2 days in 17.

![Year by year, real quotes on SPY](results/real_years.png)

**The crashes.** They hold few independent trades, so they are shown without a pass limit.

| SPY straddles sold | Number | Band / daily, at expiry | Band / daily, daily risk | Every 2 days / daily, at expiry | Band / daily, if nobody exercised early | Average, band | Worst, daily hedging | Worst, band |
|---|---|---|---|---|---|---|---|---|
| Sept. 2008 to March 2009 | 58 | 0.99 | 0.99 | 0.92 | 0.99 | -12 | -142 | -135 |
| Feb. to April 2020 | 62 | 1.03 | 1.03 | 1.26 | 1.10 | -28 | -121 | -131 |

**In 2020 the average hides the danger.** The band lets the hedge be up to 0.10 off target. On 12 March 2020 the fund fell more than 9% in one day, so this gap could cost up to 0.9% of the price of the fund, for a premium of 2.8%. The straddle sold on 19 February took several days like this one:
-125 with the band, -77 with daily hedging. Ten others escaped because their put was exercised between 25 and 27 February. If nobody had exercised early, the band would have had 10% more risk in this crash, and 17% more on IWM. That is the price of the rule: small on a normal day, large on such a day.

**The worst trade is not in a crash.** It was sold on 8 January 2018, at a vol of 7%, for a premium under 2% of the price of the fund. The market then rose 4% and lost 9% in six sessions. The trade cost three times its premium with both rules.

## 2. Does the result hold when something changes?

**The width of the band.** Risk at expiry against daily hedging:

| Width | SPY | QQQ | IWM | Hedge trades, SPY |
|---|---|---|---|---|
| 0.05 | 1.006 | 1.001 | 1.000 | 13 |
| 0.10 | 1.009 | 1.009 | 1.014 | 9 |
| 0.15 | 1.032 | 1.035 | 1.048 | 7 |
| 0.20 | 1.064 | 1.051 | 1.095 | 5 |
| 0.30 | 1.142 | 1.140 | 1.176 | 3 |

Risk rises at each step, on the three funds. There is no special width: 0.10 is a compromise, and it was fixed before these quotes were seen.

**The other choices.** Band 0.10 against daily hedging, risk at expiry:

| | SPY | QQQ | IWM |
|---|---|---|---|
| As above | 1.009 (0.998 to 1.024) | 1.009 (0.997 to 1.021) | 1.014 (0.999 to 1.030) |
| No hedging cost | 1.009 (0.998 to 1.024) | 1.009 (0.997 to 1.021) | 1.014 (0.999 to 1.030) |
| Hedging cost x5 | 1.010 (0.998 to 1.024) | 1.009 (0.997 to 1.021) | 1.014 (0.999 to 1.031) |
| Without the sales of 2008 and 2020 | 1.009 (0.996 to 1.027) | 1.012 (0.998 to 1.025) | 1.012 (0.995 to 1.030) |
| Delta keeps the vol of the day of sale | 1.003 (0.990 to 1.021) | 1.009 (0.995 to 1.023) | 1.016 (1.002 to 1.032) |
| No option exercised early | 1.004 (0.985 to 1.028) | 1.005 (0.989 to 1.019) | 1.016 (0.991 to 1.044) |

Nothing in this table changes the answer: the top of the interval stays below 1.05 everywhere. IWM without early exercise comes closest, at 1.044.

## 3. The skew: how much to correct?

Implied vol usually rises when the S&P 500 falls. So a seller should hold less of the index than Black-Scholes says, to offset the loss on vol. How much less?
The usual shortcut takes the slope of VIX on the index. The table compares each part of this slope with the plain delta, with daily hedging.

| Share of the VIX slope | Daily risk, SPY | Risk at expiry, SPY | Average result, SPY | Daily risk, QQQ | Daily risk, IWM |
|---|---|---|---|---|---|
| A quarter | -5% (-6.3 to -4.3) | -8% (-10 to -6) | -0.9 (-1.4 to -0.3) | -4% | -2% |
| **A third** | -7% (-7.8 to -5.1) | -10% (-12 to -8) | -1.2 (-1.9 to -0.4) | -4% | -3% |
| Half | -8% (-9.9 to -5.7) | -13% (-16 to -10) | -1.7 (-2.9 to -0.6) | -5% | -3% |
| All of it | -5% (-9.2 to 1.3) | -14% (-19 to -7) | -3.5 (-5.7 to -1.2) | -3% | +1% |

**A part of the correction works, all of it does not.** Daily risk falls until about half, then rises again. With all of it, the gain on daily risk is not clear on any fund. The average result falls at each step, because fewer futures are held while the index rises over time.

**Why a third and not all.** VIX follows the option at the money, and the money moves. When the index falls 1%, the at-the-money strike moves down the smile to an option that was already dearer.

| Slope on the index return | SPY, 2008-2025 | S&P 500 index, July to December 2022 |
|---|---|---|
| At-the-money vol | -1.51 | -0.55 |
| Smile, by log strike | -0.94 | -0.59 |
| Vol of the option sold | **-0.54** (interval -0.63 to -0.43) | **0.00** (interval -0.10 to 0.10) |

The first line is roughly the sum of the two others: most of the rise in at-the-money vol is a move along the existing smile, and only the rest is a real loss for the option already sold. At the end of 2022 that rest was zero. Traders call this *sticky strike*.
Over eighteen years the at-the-money vol moved 1.6 times the slope of the smile, close to the 1.5 usually reported on index options (Bergomi's skew stickiness ratio). A third comes from that 1.5: 1 is a change of strike, 0.5 is real. It was set before seeing any real quote. The slope of VIX is estimated on the two years before each sale, so the first sales use index values of 2006 and 2007, but no option price.

![Vol of the money and vol of the option sold, end of 2022](results/vol_moves.png)

**What to use.**
- **A third of the correction, if risk is what counts.** It lowers both risks on the three funds. It is an insurance: average over risk is lower.
- **Half lowers risk a little more and costs more,** 1.7% of the premium instead of 1.2%. The third was fixed before the quotes, so it stays the rule. Half is a lead.
- **Not all of it.** Daily risk is no better than with a third, and the average result becomes negative.
- **The band works with it.** The band with a third of the correction has 8% less risk at expiry and 5% less daily risk than plain daily hedging, with 10 trades. Compared with daily hedging on the same corrected delta, it adds 2% of risk (interval 1 to 4).

**Six months can mislead.** The first quotes used here were those of July to December 2022, on index options. Every correction raised daily risk, and the conclusion was then to keep the plain delta. SPY gives the same answer on the same months (+4% for a third, +31% for all of it), so it was not an error.
But those months are not typical: a third of the correction lowers daily risk in 15 years out of 18. Even over 104 sales in a row, the size of that sample, the full correction raises risk at expiry in 35% of the cases.

## 4. Is this a winning strategy?

**No, it is a hedging rule.** It says how to manage a sold option, not whether to sell it. That depends on the price received:

| Option sold at | Average P&L with the 0.10 band, % of premium | Interval | Sharpe |
|---|---|---|---|
| **Real bid, SPY, 2008-2025** | **2.1** | **-2.1 to 5.8** | 0.35 |
| Real bid, QQQ, 2011-2025 | 1.2 | -2.5 to 4.7 | 0.22 |
| Real bid, IWM, 2008-2025 | 3.4 | 0.4 to 6.3 | 0.59 |

The options were sold at 0.84 x VIX on average on SPY, from 0.76 in 2021 to 0.95 in 2008. The gain is small, and clear on one fund out of three only. On SPY the average was negative in 6 years out of 18: 2008, 2012, 2014, 2018, 2022 and 2024. On the index options of July to December 2022, sellers lost 7% of the premium on average with the band and 9% with daily hedging.
The Sharpe ratio also flatters a trade that earns a little often and loses a lot rarely.

## Where the rule comes from

**The 0.10 band was not chosen on these quotes.** It was one of the seven rules of a first study, which covered 1990 to 2026 with option prices computed from VIX, for lack of quotes. The limit of 1.05 and the third of the skew correction also date from before the quotes.

**The period was then changed, after seeing the results of both.** Once quotes were found, a computed price had no reason to stay next to a real one. The study now covers only the years where everything is observed. The first study is kept apart in [first_study](first_study/README.md), with its code and its tables. What the change does:

| | First study, computed prices, 1990-2026 | This study, real quotes, 2008-2025 |
|---|---|---|
| Risk of the band against daily hedging, S&P 500 | 1.006 (0.998 to 1.015) | 1.009 (0.998 to 1.024) |
| The same, Russell 2000 | 1.012 (1.000 to 1.027) | 1.014 (0.999 to 1.030) |
| Average gain of the band | 0.3% of the premium, clear | 0.0%, not clear |
| Average gain of hedging every 5 days | 1.8%, not clear | -0.4%, not clear |
| Average gain of hedging every 10 days | 4.5%, clear | -0.6%, not clear |
| All of the skew correction, daily risk | -20%, clear | -5%, not clear |
| Average P&L of selling, with the band | 7.0% of the premium, clear | 2.1%, not clear |

**The verdict on the risk of the band is the same. The rest was too good in the first study.** So nothing in the answer above rests on it. Two things are lost: the years 1990 to 2007, and three markets without quotes (Dow Jones, gold, oil).

## Method

1. **Same options, same price for all rules.** An error on the price nearly cancels out in the comparison.
2. **Real quotes.** Expiry nearest 30 days, strike nearest the forward, sold at the bid, marked at the mid. A trade is dropped if its quotes are missing on more than two days: 1 on SPY, 13 on QQQ, 4 on IWM.
   - **Forward:** price of the fund, plus interest, less the dividends that go ex before expiry. The options are quoted after the closing price of the fund, and the fund can move in between (1% on 27 October 2022). So its price is read in the options themselves, by put-call parity, on the nearest expiry that comes before the next dividend.
   - **Vol:** from the option out of the money, call or put, because early exercise hardly changes its price.
   - **Early exercise:** the options on the funds can be exercised at any time. A call is exercised at the last close before a dividend worth more than keeping the option, a put when the interest on the strike is worth more than keeping it. The seller pays the exercise value, buys back the other option at its ask and closes the hedge. This ends 900 of the 3,682 trades on SPY.
     Without this rule, the seller would keep money that a careful buyer never leaves.
3. **Hedge.** Black-Scholes delta, with the vol of the option on the day. It is computed once a day from the closing quotes, and the hedge is traded at the price of the fund at that moment. Costs are half a tick of the future (0.125 point on the S&P 500 and Nasdaq 100, 0.05 on the Russell 2000), in proportion of the price of the fund.
4. **Intervals** draw blocks of three months, because trades sold on successive days overlap.
5. **Tests** check the pricing, that no rule has an edge in a random market, that waiting pays in a market that zigzags and costs in one that trends, that no future data is used, and that the readers of quotes find the vols, the slope and the rate
   of a made-up market. The results on real quotes are computed by two separate engines, which agree.

## Assumptions, and how much they matter

| Assumption | Does it matter? | Evidence |
|---|---|---|
| Crossing costs half a tick | **Little for risk** | Same ratio with no cost and with five times the cost |
| Vol used in the delta: the day's or that of the sale | **Little** | Ratio 1.009 or 1.003 on SPY |
| Past crashes are typical | **Little for the ratio, a lot for the worst trades** | Ratio 1.009 with or without 2008 and 2020 on SPY. But see March 2020 above |
| Buyers exercise early when it pays | **Little for the ratio, more for the average** | If nobody does: ratio 1.004 (0.985 to 1.028) on SPY, and selling earns 3.8% of the premium on average instead of 2.1%. The truth is in between |
| Option sold at the bid | **Little** | Half the spread is 0.7% of the premium on SPY, 0.3% on index options in 2022 |
| Interest on the premium and on the margin is ignored | **Small, not tested** | |
| Hedge traded at the very price that sets the delta | **Not tested.** A real order is sent a little before or after | |

## Limits

- **March 2020.** The band did clearly worse than daily hedging. Nothing here says how to avoid it: a narrower band in a crash is an idea, not a result.
- **The verdict on IWM is less solid than the two others.** It missed the limit by 0.002 before an error on dividends was corrected (step 9 of the plan), and passes since. It also passes if nobody exercises early.
- **Early exercise is a rule here, not an observation.** The quotes do not say which options were really exercised. Some buyers forget, others exercise earlier.
- **The index moves are not new.** The first study already covered 2008-2025. The quotes bring new option prices, not a new history. The band was one rule among seven there and not the favourite, which limits the risk of a lucky choice but does not remove it.
- **The period was changed after seeing the results.** See [Where the rule comes from](#where-the-rule-comes-from) for what it changes.
- **The main result rests on one source of quotes.** Its quality was tested by a comparison with the other source on the 104 common sales. At-the-money vols differ by 0.11 point on average. The correlation of the P&L is 0.94, just under the 0.95 asked in the plan:
  on 20 sales the two sources do not have the same nearest expiry. On the 84 others it is 0.99, so the data was kept.
- **Fewer trades before 2013,** about 100 a year against 250 later, because weekly expiries were not listed that far ahead. So the crash of 2008 weighs less than it should.
- **Closing quotes only.** A desk can also hedge during the day.
- **One maturity, one option.** Nothing here says that 0.10 is right for a single stock or a one-week option.
- **Eighteen years hold few crashes**, and the next one may be different.

## What was planned and what was not

[PLAN.md](PLAN.md) gives the question of each step, written before its results, and every change made since.

| Step | Result |
|---|---|
| 1. Weekly against daily hedging, on the model | **Did not pass** |
| 2. Skew correction, on the model | Passed, then contradicted by step 3 |
| 3. Six months of real quotes, three conditions | Two met: correlation between model and real P&L of 0.91 (0.90 required, so narrowly), and a band that keeps daily risk. **The skew correction failed** |
| 4. The band with the skew, on two other markets, and the price of the option, on the model | **Passed** |
| 5. Why steps 3 and 4 seem to disagree on the skew | Explained by marks and by the period |
| 6. Eighteen years of real quotes, with two crashes | **Passed on SPY.** Holds on QQQ, not on IWM (changed by step 9). A third of the skew correction is useful after all, the full one is not |
| 7. Seven statements that rested on the model only, tested on real quotes | **All seven confirmed on SPY.** The average gains given by the model are not |
| 8. One period only, 2008-2025 | Decided after seeing the results. No verdict changes |
| 9. An error on dividends, corrected | **SPY and QQQ still pass, IWM now passes** (1.030 instead of 1.052, for a limit of 1.05). Selling earns less: 2.1% instead of 3.5% |

The band widths other than 0.10 and half of the skew correction are leads, not findings: they were first tried after seeing results.

Hedging bands (Whalley and Wilmott, 1997), sticky strike (Derman, 1999) and deltas corrected for the skew (Hull and White, 2017) are known. What is added here: the band measured on eighteen years of real quotes, and a worked case where a model, six months of quotes
and eighteen years of quotes give three different answers on the skew.

## Files

| File | Content |
|---|---|
| `spy_quotes.py` | The study: eighteen years of quotes on SPY, QQQ and IWM |
| `real_quotes.py` | Six months of quotes on S&P 500 index options |
| `pricing.py`, `market_data.py` | Pricing and intervals, downloads of indices and vol indices |
| `PLAN.md` | Questions and tests, written first, with the changes made since |
| `tests/` | Thirty-four tests, no download needed |
| `results/` | Every table behind this page: averages, statistics and charts, no series of prices |
| `first_study/` | The first study, 1990-2026, with prices computed from VIX. Not used for the answer |

## Run

```
pip install -r requirements.txt
python spy_quotes.py all # SPY, QQQ and IWM, once the files are in data/private (see below)
python real_quotes.py    # index options, July to December 2022 (250 MB download)
python -m pytest -q
```

## Data

No price, quote or index value is stored here. `results/` holds averages, statistics and charts.

- **Indices.** Yahoo Finance and FRED, downloaded at run time. VIX, VXN and RVX, and the other vol indices of the first study, belong to Cboe. The dividends of the funds come from Yahoo Finance too.
- **Quotes on index options, 2022.** The free sample of [HistoricalData.net](https://historicaldata.net), downloaded at run time from its publisher.
- **Quotes on SPY, QQQ and IWM, 2008-2025.** The "Historic Options Dataset" of P. Dubach, taken from this [public copy](https://github.com/anahatsingh-ui/options-dataset-hist), version 37f6c45, 1.6 GB. The script does not download it. To run the study again, copy its folders `spy`, `qqq` and `iwm` into `data/private/`.

This is a study, not investment advice.

## References

- Bergomi, L. (2009). Smile dynamics IV. *Risk*.
- Derman, E. (1999). Regimes of volatility. *Risk*.
- Hull, J. and White, A. (2017). Optimal delta hedging for options. *Journal of Banking & Finance*, 82, 180-190.
- Whalley, A. E. and Wilmott, P. (1997). An asymptotic analysis of an optimal hedging model for option pricing with transaction costs. *Mathematical Finance*, 7, 307-324.

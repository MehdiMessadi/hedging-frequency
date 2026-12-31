# Written before any result was computed (30 December 2026)

**Question.** A trader sells a one-month at-the-money straddle on the S&P 500 and hedges the delta with futures. Should the hedge be adjusted every
day, or less often?

**Why it is not obvious.** Hedging less often saves costs and leaves more risk. It also changes the average result if the index trends or zigzags.

**Rules.** Every day (reference), every 2, 5 and 10 days, only when the delta is more than 0.10 away from target, the Whalley-Wilmott band, never after the sale.

**Main test.** Every 5 days against every day: difference in average P&L, in % of the premium. It counts if the 95% interval excludes zero over 1990-2026 AND
the sign is the same in both halves (split at the end of 2007). Risk is judged by the standard deviation and the average of the worst 5% of trades.

**Costs.** The E-mini tick is 0.25 index point, so crossing costs 0.125 point per unit of delta. Shown also at 5 times that.

**Implied vol.** 0.85 x VIX. All rules sell the same option at the same price, so this should matter little: checked at 0.75, 1.00.

**Secondary.** The same comparison on 1950-1989, with the past 63-day volatility in place of VIX, which did not exist.

## Changes after the plan
- 1950-1989 is now run without costs. The first run charged today's tick to an index worth 17 to 350 points, which made costs absurd.
- Added after seeing the results: other band widths (0.05, 0.15, 0.20, 0.30), the band result by half, and the P&L at other sale prices.
- Added last: the table of assumptions, including a delta recomputed with each day's VIX.

# Second question, written before its results (30 December 2026)

**Which delta?** Implied vol usually rises when the index falls. The delta is corrected by vega times the slope of the change in implied vol on the index return, estimated on
the previous 504 days and known at the close.

**Test.** Daily hedging, corrected against plain delta. (a) Standard deviation of the daily mark-to-market P&L, marking the option at 0.85 x the VIX of the day.
(b) Standard deviation of the P&L at expiry. The correction is useful if (a) falls in both halves of the sample, with an interval that excludes zero.
Half of the correction is shown too, because VIX moves more than the vol of a fixed strike.

# Third step, written before any real quote was seen (30 December 2026)

**Real quotes.** The same straddles on S&P 500 options from July to December 2022, sold at the bid and marked at the mid. Six overlapping months cannot prove a strategy. They can check the model.

**What would prove the long study wrong.** (a) The correlation between model and real P&L is below 0.9. (b) The corrected delta does not cut daily risk on real quotes. (c) The 0.10 band raises
daily risk by more than 5%. Whatever comes out is reported.

**Outcome.** (a) 0.91, passed, narrowly. (b) Failed: +31%. (c) +1%, passed. Added after seeing this: the quarter correction, and the split between at-the-money vol, smile and fixed strike.

# Fourth step: does the band survive its weak points? (30 December 2026)

Written after the first study and before running any of the tests below. The data of tests B and C had not been downloaded. This step was prepared and run apart from the second and third steps,
without their results: that is why the skew is studied twice, with different choices.

The first study found, on the S&P 500, that hedging only when the delta is more than 0.10 off target
gives the same risk as hedging every day, with about half the trades. These tests ask whether that finding holds when its weak points are removed.

### What is measured, and why
**Risk ratio** = standard deviation of the P&L with the band, divided by the standard deviation with daily hedging. The average gain is shown but is
not a criterion: it was 0.32% of the premium, about one basis point of the notional, too small and too dependent on costs to rest a conclusion on.

**A test passes if** the upper end of the 95% interval of the risk ratio is below 1.05 AND the band uses at most 60% of the trades of daily hedging.
- Why 1.05: hedging every 2 days, which trades about as often as the band, had a ratio of 1.15. A margin of 0.05 is a third of that damage.
- Why 60%: "half the trades" was 10 against 21. 60% leaves a little room without emptying the claim.
- Interval: blocks of 63 days drawn at random, the same blocks for both rules, 5,000 draws. Trades sold on successive days overlap, single days cannot be drawn.

### Test A. The skew
When the index falls, implied vol usually rises. The delta should include that. New target:

    delta = Black-Scholes delta + f x vega x b

- b = move of 0.85 x VIX for a 100% move of the index: slope of a regression on the past 252 days, known at the close where the hedge is traded.
- f = share of that move which reaches an option whose strike does not change. When the index moves, an at-the-money vol changes for two reasons:
  the smile is read at another strike, and the whole smile shifts. Only the second changes the vol of the option already sold. If the at-the-money vol moves 3/2
  times the slope of the smile (the usual figure for index options, Bergomi's skew stickiness ratio), the share is (3/2 - 1) / (3/2) = 1/3.
- **Main case f = 1/3.** f = 0 (no skew) and f = 1 (all of it) are shown as the two ends.

Passes if the criterion above is met with f = 1/3 on 1990-2026, and the ratio is below 1.05 in each half (split at the end of 2007).
Same S&P 500 history as before, so this is a robustness check, not a confirmation.
Secondary: does the skew delta itself lower the risk of daily hedging?

### Test B. Other markets, never used in the first study
Same rule, same 0.10, nothing adjusted. Vol = 0.85 x the vol index of the market. Black-Scholes delta.
- **Main: Nasdaq 100 (VXN) and Russell 2000 (RVX). Both must pass.** They are the two other US indices with a long vol index and a liquid future.
- Secondary: Dow Jones (VXD), too close to the S&P 500 to count as proof. Gold (GVZ, GLD fund) and oil (OVX, USO fund), far from equities, the hardest case.
- Costs: half a tick of the future: 0.125 point (Nasdaq), 0.05 (Russell), 0.5 (Dow). Gold and oil: 1 basis point of the price.
- Secondary: at the same number of trades, is the band less risky than hedging every 2 days?

### Test C. The price of the option, against real quotes
0.85 x VIX is an assumption. Two published series come from real option prices:
1. **VXO**, the first version of VIX, an average of at-the-money implied vols on the S&P 100, 1986-2021. Its published level is inflated by a
   trading-day conversion; multiplying by sqrt(22/30) removes it (Carr and Wu, 2006).
2. **PUT**, the Cboe index that sells a one-month at-the-money put every month at traded prices. When the put expires worthless,
   the return of the index over the month gives back the premium it received.

0.85 is kept if the average ratio to VIX is between 0.80 and 0.90 with each series. If not, the README must say so. Then the hedging comparison is run again with VXO x sqrt(22/30) in place of
0.85 x VIX, so that the option price no longer rests on an assumption (1990-2021).

### Whatever comes out
Every result is reported, passed or not. Any change made after this point is listed below.

### Changes after the fourth step
- **Data source.** The Cboe files could not be downloaded directly. The same series come from FRED (VXN, RVX, VXD, GVZ, OVX, VXO) and Yahoo Finance (PUT, which starts there in August 1996, not 1990).
- **PUT, all months instead of the months when the put expires worthless.** The first run, done as planned, gave 0.81 x VIX on 152 months. It kept only months when the index had risen, and ignored
  three things: dividends and interest in the forward, a strike taken just below the market, and expiries moved by a holiday. The final version corrects them and uses all 364 months: 0.87. Both are inside the range set above.
- **PUT, start the day after the sale.** The closes published by Yahoo are wrong on several sale days in 2015 (on 21 August the index shows +4.0% while the S&P 500 loses 3.2%). This moves the average by 0.002.
- **PUT, kept as an average only, and as the weakest source.** The daily file published by Yahoo has more errors than first seen: +35% on 13 March 2020 while the S&P 500 gains 9%, and 21 days from 2015 to 2019 that repeat the value of the day before. The average is 0.87 with or without the three months
  that start or end on a doubtful day. The file of Cboe itself is not used: its terms allow personal use only, and publishing asks for a written consent. The best check of the option price is now the quotes on SPY (step 6): 0.84 x VIX, inside the range set above.
- **Added after seeing the results:** the volume traded by the band, the interval of the average gain on each market, the skew delta on the other markets, the correlation of each market with the S&P 500, and the average P&L at the VXO vol by period.
- **First study.** Prices are now loaded by `market_data.py`, and `hedge` takes the skew as an option. The first study counted 9,290 trades, there are now 9,295. One comes from one more
  day of data. The other four come from four days without a VIX in the first download (1 March 1991, 31 January and 26 November 1997, 31 December 1999): they were dropped, although the index had moved. On three of them no VIX was
  published and the value of the day before is used, on the fourth the published value is. No figure moves by more than 0.2 (in % of the premium).

# Fifth step, putting the two together (30 December 2026)

Written after reading the results of steps 2 to 4, and before running what follows. The two skew studies seem to disagree: step 4 finds that a third of the correction lowers risk at expiry on the long sample, step 3 that the
full correction raises it on real quotes. Two checks should say why.

1. **The model on the dates of the real quotes.** The P&L at expiry depends on the path of the index and on the hedge, not on how the option is marked in between. If the model, on the same 104 dates, also shows a higher risk at expiry with
the full correction, then that rise comes from the period, and only the rise in daily risk is a failure of marking with VIX.
2. **A third of the correction on the real quotes.** The size was fixed in step 4 without seeing them. The quarter and the half are already known (-9% and -3% at expiry, +3% and +10% daily), so the result should fall between them.
It can confirm nothing: six months are about five independent trades.

**Outcome.** (1) Yes. On the same dates the model gives +26% at expiry and +10% in daily risk with the full correction, against +41% and +31% on real quotes. The period explains most of the rise at expiry and a third of the
rise in daily risk. The rest comes from the gap between VIX and the vol of the quotes. (2) -9% at expiry, +5% in daily risk, between the quarter and the half for daily risk as expected.

**Added after seeing this:** the quarter and the third on the long sample, the same comparison on every run of 104 sales of the long sample, the interval of the slope for a fixed strike, and the Sharpe ratio at the VXO vol.

# Sixth step: eighteen years of real quotes, with two crashes (30 December 2026)

Written before opening any quote of this source. Only its description had been read.

**Why.** Step 3 rests on six months without a crash. The first question of a desk is: what about 2008 and March 2020?

**Data.** End-of-day bid and ask of all options on the SPY fund, January 2008 to December 2025, from the public dataset of P. Dubach (MIT licence). QQQ (Nasdaq 100, from 2011) and IWM (Russell 2000, from 2008) come from the same source and are the
secondary markets. **Every period is used, none is chosen.** The source is checked first (see Gate).

**Trades.** The rules of step 3, unchanged: one straddle sold at every close where an expiry lies 26 to 35 days away, the nearest to 30 days, strike nearest the forward, sold at the bid, marked at the mid, held to expiry.
A trade is dropped if its quotes are missing on more than two days. Hedge in the future: half a tick is 0.0125 point of SPY, 0.003 of QQQ, 0.005 of IWM.

**What differs from the S&P 500 index options.**
- SPY pays dividends: the hedge follows the forward given by put-call parity, which already contains them.
- SPY options can be exercised early. The study holds them to expiry. The effect is largest for calls just before the quarterly dividend, so the main result is also shown without the expiries of March, June, September and December.
- The interest rate is the 13-week bill rate, because parity is only approximate for these options.

**Gate, looked at first.** On the dates common to both sources (July to December 2022), SPY must agree with the index quotes of step 3: correlation of the P&L at expiry above 0.95, and an average gap in at-the-money vol below 0.5 point. If not, the
source is not used, and this is reported.

**Main test, SPY 2008-2025.** Band 0.10 against daily hedging, plain delta. Passes only if all three hold:
1. risk at expiry: top of the 95% interval of the ratio below 1.05,
2. daily risk: top of the 95% interval of the ratio below 1.05,
3. at most 60% of the trades.

The limits are those of step 4. Intervals draw whole quarters, by date of sale.

**Shown whatever they say, without a limit because they hold too few independent trades:** the ratio for each year, for the sales of September 2008 to March 2009 and for those of February to April 2020. QQQ and IWM with the same three conditions.

**The skew.** The README says: keep the plain delta for a book marked every day. This is dropped if a third of the correction lowers daily risk on SPY with an interval that excludes zero. The slope of the vol of a fixed strike on the index return is
measured again, in total, by year and in the two crashes.

**The price.** At-the-money vol over VIX by year, and the average P&L of selling at the real bid, with its interval. No limit: this is a description.

**Gate, result, written before running the main test.** As written, it fails by a hair: the correlation is 0.944 for a limit of 0.95. The gap in vol passes (0.17 point). The cause is the way the gate was written: for 20 of the 104 sales the nearest expiry to
30 days is not the same on SPY and on the index, so two different options are compared. On the 84 sales with the same expiry the correlation is 0.996. The two sources agree on the same options, so the source is kept.

**One rule made precise before running the main test.** A bid of zero counts as a quote. Far from the money it is the real one, and calling it missing would drop the straddles that moved the most.

**Two corrections made after the first run.** Neither changes a verdict.
- Sales whose expiry falls after the end of the data are removed. The first run closed them on the last day available. SPY, risk at expiry: 1.017 before, 1.016 after.
- The forward needs four strikes within 3% of the price. QQQ and IWM traded near 50 with strikes 1 apart, so only three fit, and almost all of 2009 was missing for IWM. When fewer than four fit, the four nearest within 6% are now used.
  The number of straddles goes from 3,665 to 3,675 on SPY, 3,245 to 3,354 on QQQ, 3,501 to 3,663 on IWM. Risk at expiry, top of the interval: SPY 1.044 before and after, QQQ 1.018 then 1.020, IWM 1.054 then 1.052.

**Outcome.**
- **Main test, SPY: passed.** Risk at expiry 1.018 (0.996 to 1.044), daily risk 1.021 (1.013 to 1.030), 47% of the trades.
- **QQQ: the three conditions hold.** Risk at expiry 1.005 (0.991 to 1.020), daily risk 1.018 (1.010 to 1.026), 47% of the trades.
- **IWM: does not pass.** Risk at expiry 1.020 (0.992 to 1.052) for a limit of 1.05. The two other conditions hold.
- **The crash of 2020 is the weak point.** On the 62 sales of February to April 2020 the band raises risk at expiry by 12% and daily risk by 11%. On the 51 sales of September 2008 to March 2009: +5% and -2%.
- **The advice on the skew is dropped, as written above.** A third of the correction lowers daily risk on SPY by 7% (5% to 8%), and risk at expiry by 10%. July to December 2022 was not a typical period: on those months SPY gives the same result as the
  index options, against the correction, but 15 years out of 18 go the other way.
- **Price.** At-the-money vol is 0.84 x VIX on average. Average P&L with the band at the real bid: 3.5% of the premium, interval -0.9 to 7.4.

**Added after seeing this.** The average result of each rule against daily hedging, the row of July to November 2022 on SPY, and the look at the worst trades.

**Changed before publishing.** The script no longer downloads the quotes of this step, the README says where to get them. No result changes.

# Seventh step: the real quotes first, the model second (30 December 2026)

Written after reading step 6 and before running what follows. Rules and limits do not change.

**Why.** Real quotes are better evidence than prices computed from VIX. So the main results must come from the quotes of 2008-2025, and the model must serve for what the quotes do not cover: the years before 2008, and markets without quotes. Several statements still rest on the model alone.
Each one is now tested on SPY. QQQ and IWM are shown next to it.

| Statement that rested on the model only | It is confirmed on SPY if |
|---|---|
| 1. No other rule does as well as the band with so few trades | Every 2, 5 and 10 days, never, and Whalley-Wilmott all have a higher risk at expiry than the band 0.10 |
| 2. Risk rises steadily with the width of the band | Risk at expiry rises at each step from 0.05 to 0.10, 0.15, 0.20 and 0.30. Whatever comes out, 0.10 stays the rule: picking another width now would be choosing after the fact |
| 3. The band halves the trades, not the volume | The fall in volume is below 25% |
| 4. The cost of a hedge does not change the conclusion on risk | With no cost and with five times the cost, the top of the interval of the ratio at expiry stays below 1.05 |
| 5. The conclusion does not come from the crashes | Without the sales of 2008 and 2020, the same limit is met |
| 6. The vol used in the delta matters little | With the vol of the day of sale in place of the vol of the day, risk at expiry moves by less than 5% |
| 7. A small part of the skew correction is enough | A quarter and a half also lower daily risk, with an interval below 1. The third and the whole are already known |

**Can the model be trusted before 2008?** It is run on the same sales as the quotes, same dates and same options, only the vol comes from VIX. For the band, it is trusted if its ratio at expiry is within 0.02 of the ratio on quotes, on the three funds.
For the skew, step 6 already says that it is not reliable day by day.

**Already seen, so not a test:** the weekly rule on real quotes, +0.1% of the premium against daily hedging (interval -3.3 to 3.0), and the figures of step 6.

**Outcome.** The seven statements are confirmed on SPY.
1. Risk at expiry against daily hedging: every 2 days 1.25, 5 days 1.64, 10 days 1.92, never 2.63, Whalley-Wilmott 1.08, against 1.018 for the band. The order is the same on QQQ and IWM.
2. 1.008, 1.018, 1.043, 1.063 and 1.155 from 0.05 to 0.30. It also rises at each step on QQQ and IWM.
3. The volume falls by 11%.
4. Top of the interval: 1.044 with no cost, 1.043 with five times the cost.
5. 1.006 (0.989 to 1.030) without the sales of 2008 and 2020. IWM, which failed in step 6, is then at 1.006 (0.983 to 1.031): its failure comes from the crashes.
6. Risk at expiry moves by less than 1%. The ratio of the band is 1.007.
7. Daily risk: -6% for a quarter (interval -6.4 to -4.5), -9% for half (-10.3 to -6.1).

**The model against the quotes on the same sales.** For the band, the gap is 0.013 on SPY, 0.008 on QQQ and 0.000 on IWM, so the model is trusted for it. For the full skew correction, the model gives -24% of daily risk and the quotes -6%.

**What gets worse.** The average gains given by the model are not found on real quotes: +0.1% for every 5 days instead of +1.8%, +0.1% for the band instead of +0.3%, +0.9% for every 10 days (interval -3.3 to 4.7) instead of +4.5%. No interval excludes zero.

**Added after seeing this.** The model on 1990-2007 only, with its interval. Half of the correction lowers daily risk a little more than a third (-9% against -7%) and costs more (1.7% of the premium against 1.1%). It is a lead: the third stays the rule.

# Eighth step: one period only (30 December 2026)

**Decided after seeing every result above.** The study now covers January 2008 to November 2025 only (from April 2011 for QQQ), the years where the options have real quotes. Before, computed prices from 1990 stood next to real ones, and the reader had to sort them out.

**What leaves the study:** the prices computed from VIX, so the years 1990 to 2007, and the Dow Jones, gold and oil, which have no quotes here. Steps 1, 2, 4 and 5 rest on them. Their code and tables are kept in `first_study/`.

**What does not change:** the rules, the 0.10 band, the limits, the list of trades. No verdict changes: the band passes on SPY, holds on QQQ, does not pass on IWM. The band and the limit of 1.05 come from the first study, and the README says so.

**What the change hides if it is not said.** The average gains were better in the first study, and the Russell 2000 passed there. The README shows both side by side.

**Added:** the three funds on the period common to them, from 18 April 2011. Risk at expiry of the band: 1.016 (0.993 to 1.045) on SPY, 1.005 (0.991 to 1.020) on QQQ, 1.023 (0.991 to 1.061) on IWM. Same verdicts.

# Ninth step: an error on dividends, and its correction (30 December 2026)

Written after finding the error and before running anything with the correction.

**The error.** On the funds, the forward came from put-call parity, which was said to "already contain the dividends". This is true for the index options, not for the funds: their options can be exercised early, so a call keeps a part of the dividend. When a dividend lies ahead, the forward from parity is
too high by 0.09% of the price on SPY on average, a fifth of the dividend. It then falls back to the price at expiry, and the hedge shows a gain or a loss that does not exist. When no dividend lies ahead, parity and the new formula agree (0.01% apart on SPY, QQQ and IWM), so the formula is right.

**The correction, the same for the three funds.**
1. **Forward** = closing price of the fund / discount factor - dividends that go ex between that day and expiry. The dividends are the real ones (Yahoo Finance, same amounts as in the dataset for SPY and QQQ, the dataset has none for IWM).
2. **Vol** from the option out of the money, call or put, because early exercise hardly changes its price.
3. **Early exercise.** Holding a sold option after its buyer should have exercised it would be a gain that nobody gets. A call is exercised at the last close before the ex-date if the dividend is worth more than the put of the same strike plus the interest on the strike. A put is exercised when the interest
   on the strike until expiry is worth more than the call plus the dividends. The trade then ends at that close: the exercise value is paid, the other option is bought back at its ask, the hedge is closed. All rules end on the same day.

**What it can change.** All the numbers of steps 6, 7 and 8 on the funds. Rules, limits and verdict conditions stay the same. The new numbers replace the old ones whatever they are, and the README says which verdicts change. The index options of 2022 are not concerned: they cannot be exercised early.

**The first run of the correction was wrong too, and it was redone.** It passed on the three funds, but the comparison with the index options of 2022 got worse: on the 84 sales with the same expiry, the correlation fell from 0.996 to 0.96. The cause: the options are quoted after the closing price of the fund. On 27 October 2022 the fund lost 1% in between,
so the closing price did not match the quotes. Point 1 is replaced by this:
- the price of the fund is read in the options, by put-call parity, on the nearest expiry that comes before the next dividend, where early exercise has almost no value,
- when a dividend comes before every expiry (9% of the days on SPY, mostly before 2011), the nearest expiry is used, less the part of the dividend that parity forgets there. This part is measured on the other days: 42% on SPY, 24% on QQQ, 16% on IWM,
- the dividends until expiry are then removed, as planned. Points 2 and 3 do not change.

The correlation is then 0.997 on the same expiries when options are held to expiry, as index options are, and 0.990 with early exercise. The gap in at-the-money vol falls from 0.17 to 0.11 point.

**Outcome.** Risk at expiry of the band against daily hedging:

| | Before (steps 6 to 8) | After | After, if nobody exercised early | Verdict |
|---|---|---|---|---|
| SPY | 1.018 (0.996 to 1.044) | 1.009 (0.998 to 1.024) | 1.004 (0.985 to 1.028) | Passes, as before |
| QQQ | 1.005 (0.991 to 1.020) | 1.009 (0.997 to 1.021) | 1.005 (0.989 to 1.019) | Passes, as before |
| IWM | 1.020 (0.992 to 1.052) | 1.014 (0.999 to 1.030) | 1.016 (0.991 to 1.044) | **Passes now, did not before** |

- Daily risk stays below 1.05 on the three funds (top of the interval: 1.023, 1.024, 1.031), for 48% to 50% of the trades.
- **IWM passes with and without early exercise,** so its verdict does not rest on that rule. It was 0.002 above the limit, so a small correction was enough. This is not a stronger proof than SPY and QQQ.
- **Selling earns less:** 2.1% of the premium on SPY with the band (-2.1 to 5.8), instead of 3.5%. The change comes from early exercise: 3.8% if nobody did it. QQQ 1.2% instead of 1.8%, IWM 3.4% instead of 3.8%.
- **The crash of 2020 looks milder on average:** +3% of risk for the band instead of +12%. Two reasons: the vol, so the delta, is better measured far from the strike, and ten puts are exercised at the start of the crash (25 to 27 February). If nobody exercised early it is +10%, and +17% on IWM. The straddle sold on 19 February 2020 still loses 125% with the band
  against 77%. So it stays the weak point.
- **Skew:** a third still lowers daily risk on SPY by 7% (5% to 8%) and risk at expiry by 10%. For all of it, the gain on daily risk is no longer clear (-5%, interval -9 to +1).
- **The seven statements of step 7 are still confirmed,** and the ratios of the model for the band are within 0.006 of the quotes. The common period of step 8 gives 1.011, 1.009 and 1.014.

**Added after seeing this.** The columns "if nobody exercised early", by period.

# Rules, written before the test years were scored

**Question.** You own $10 million of 5-year Treasury notes. Which hedge leaves the least daily risk?

**Hedges**

1. None.
2. Duration, 10-year: short 10-year notes with the same total DV01.
3. Regression, 10-year: short 10-year notes by the rolling beta of 5-year returns on 10-year returns.
4. Duration, 2-year and 10-year: half the DV01 in each.
5. Regression, 2-year and 10-year: rolling two-variable regression.

**Timing.** The hedge for day t+1 uses only yields up to the close of day t.

**Tuning.** The regression window is picked from 21, 63, 126 and 252 trading days, separately for hedges 3 and 5, by lowest standard deviation of daily hedged P&L from January 1991 to December 2007. Nothing else is tuned.

**Test.** January 2008 to December 24, 2026, scored once.

**Main comparison.** Hedge 3 against hedge 2: the ratio of their standard deviations, with a 95% range from resampling 21-day blocks 2,000 times. Regression wins only if the whole range is below 1. Hedge 5 against hedge 4 is the second comparison, judged the same way.

**Also reported.** Average of the worst 1% of days, how much the hedge trades, and each calendar year.

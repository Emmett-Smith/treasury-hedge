# Hedging a Treasury note: duration or regression?

You own $10 million of 5-year Treasury notes. If rates rise, they lose value, so you sell other Treasuries short to cancel the loss. This project compares two ways to decide how much to sell, on 36 years of public data, using Goldman Sachs' open source [gs-quant](https://github.com/goldmansachs/gs-quant) library.

**[Open it in your browser](https://emmett-smith.github.io/treasury-hedge/)**. Nothing to install.

![The page](screenshots/page.png)

## Result

Daily risk from January 2008 to December 24, 2026 (4,748 days). The [rules](PROTOCOL.md) were written down before these years were scored.

| Hedge | Typical daily swing | Variance removed | Average of the worst 1% of days | Hedge changes per year |
| --- | ---: | ---: | ---: | ---: |
| None | $27,708 | | −$93,575 | |
| Sell 10-year, by duration | $10,416 | 85.9% | −$39,173 | $2M |
| Sell 10-year, by regression | $9,932 | 87.1% | −$39,213 | $5M |
| Sell 2 and 10-year, by duration | $7,470 | 92.7% | −$26,692 | $3M |
| Sell 2 and 10-year, by regression | **$6,494** | **94.5%** | **−$24,631** | $17M |

- **Regression won both comparisons, modestly.** Risk was 5% lower with one hedge bond (95% range 2% to 8%) and 13% lower with two (10% to 15%).
- **The second bond mattered more than the method.** It cut risk by 28% even with plain duration.
- **It was not free.** The two-bond regression changes its hedges more than five times as much. Trading costs are not in these numbers.
- **With one bond, the worst days were no better.** The very worst day, December 17, 2008, was worse with regression.
- **A clue, not a result:** most of the one-bond lead came from 2011, 2012, 2020 and 2021, when the Fed held short rates near zero. Since 2022 the two methods have been level. I noticed this after scoring.

## The idea in five steps

1. **Price and yield move in opposite directions.** A bond pays fixed amounts. If new bonds pay more, yours is worth less.
2. **DV01** is the dollars you lose when the yield rises by 0.01 points, one basis point. On December 24, 2026, $10 million of 5-year notes had a DV01 of $4,392. For the 10-year it was $7,780.
3. **The duration hedge** matches DV01. 4,392 / 7,780 = 0.56, so sell $5.6 million of 10-year for your $10 million of 5-year. This is exact only if both yields move by the same amount.
4. **They often don't.** The short and long ends of the curve move differently, and the 5-year is in between. The regression hedge asks instead: over the last six months, when the 10-year lost 1%, how much did the 5-year lose? That slope is called beta.
5. **Two hedge bonds** can cover two kinds of move: everything shifting together, and the curve getting steeper or flatter. Holding the 5-year against the 2-year and 10-year is known as a 2s5s10s butterfly.

## What gs-quant does here

| Used, with no login | For |
| --- | --- |
| `timeseries.beta` | The one-bond regression hedge |
| `timeseries.var`, `timeseries.cov` | The two-bond regression, solved by hand from them |
| `timeseries.correlation`, `Window` | Rolling correlation and window handling |

Bond pricing, the tests, the scoring and the resampling are this project's own code. The tests check gs-quant's beta against ordinary least squares.

**What needs a Goldman client login:** pricing instruments, risk measures and Goldman's datasets. You can describe a swap without one, but asking for its price fails. `python needs_a_login.py` shows this. That is why the bonds here are priced in [hedge.py](hedge.py), about ten lines.

## Likely interview questions

**Why did regression beat duration?** Duration assumes every yield moves by the same amount. Measured betas pick up that they don't. When short rates were stuck near zero, the 5-year moved less than the 10-year, so the duration hedge sold too much.

**Then why not always use regression?** It learns from the past, so it is late when behavior changes. It trades more. With one hedge bond its lead was small and came from a few years. A desk might also prefer duration because it can be explained without a history.

**How did you avoid looking ahead?** The hedge held on a day uses yields only up to the evening before. A test changes the final day's data and checks that no earlier hedge or result changes. The window was picked on 1991 to 2007 and the years after were scored once.

**Why a 126-day window?** It had the lowest risk in the tuning years among 21, 63, 126 and 252 days. The choice barely mattered: they ran from $8,611 to $8,844. Short windows are noisy and long ones are slow. For two bonds, 252 days won.

**Why resample blocks of days and not single days?** Wild days come in clusters. Resampling single days breaks the clusters and makes the range look too narrow. I used 21-day blocks.

**What happened on December 17, 2008?** The day after the Fed cut rates to nearly zero, the 10-year yield fell 0.17 points while the 5-year rose 0.01. The short 10-year position lost about $83,000 with nothing on the other side. A hedge can add risk when the relationship behind it breaks.

**Where is convexity?** Bonds gain a bit more when yields fall than they lose when yields rise. DV01 ignores that. The daily profits here reprice each bond fully, so the effect is included. For daily moves it is small.

**Why regress returns and not prices?** Bond prices and yields drift, and two drifting series can look related when they aren't. Daily changes avoid most of that.

**Could the two-bond regression be unstable?** Yes. The 2-year and 10-year move together (correlation 0.72 here), so their two slopes can trade off against each other. That is part of why it trades more. Fixing one weight or shrinking toward the duration hedge would be a good next step.

**How is this different from principal components?** Principal components find the main shapes of curve movement, usually level, slope and curvature, and you could hedge the first two. Two-variable regression gets at the same thing by directly minimizing what is left over.

**What would you do next with a Goldman login?** Replace the made-up bonds with real notes or futures, use Goldman's pricing and risk, and charge for trading and borrowing.

## Limits

- These yields come from a curve Treasury fits each day, for imaginary bonds with exactly 2, 5 or 10 years left. You can't trade them. Treasury also changed how it fits the curve in December 2021.
- Real hedges age, trade at a spread, and cost money to borrow. Interest and financing are left out, since they barely change daily risk.
- One portfolio, one market. This measures risk only and is not a trading strategy.

## Run it

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # Python 3.10 or newer
.venv/bin/python -m pytest tests
.venv/bin/python study.py          # rebuilds data/results.json in a few seconds
.venv/bin/python fetch_data.py     # optional: refresh the yields
python3 -m http.server 8000        # the page, at http://localhost:8000
```

Data: [Daily Treasury Par Yield Curve Rates](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve), U.S. Department of the Treasury, public domain. gs-quant is Apache 2.0 licensed. This project is not affiliated with or endorsed by Goldman Sachs. Built with AI assistance.

# Moving average crossover backtest: AAPL and a 29-ticker sweep

This was my first project. I wanted to know if a simple 20/50-day moving average crossover (hold the stock when the 20-day average is above the 50-day, sit in cash when it isn't) does better than just buying AAPL and holding it. It doesn't. So I ran the same thing on 29 tickers and 19 window pairs over 2019 to 2025, to see if that was just an AAPL thing. It mostly wasn't. Out of 551 cells the strategy beats buy-and-hold on CAGR in only 7.3%. Then I picked the window pair each year from past data only, so no hindsight, and it beat buy-and-hold on Sharpe ratio for 3 of 29 tickers, with a sign test p-value of 1.5e-05. Last, I compared it to random in-and-out timing with the same time in the market. The median percentile of its CAGR there is 20.0, where 50 would mean no difference, so it's worse than random. The one thing it does do is lower the risk a bit. Its max drawdown is smaller than buy-and-hold's in 70.8% of cells, so you give up return to get a smaller drawdown.

## What I tested

- The AAPL backtest: the 20/50 pair against buy-and-hold, with a 5 bps cost on every trade and the 13-week T-bill rate on cash.
- The sweep: the same backtest on 29 tickers and 19 pairs (551 cells), and again with each trade filled one day later.
- The walk-forward test: each year from 2021 to 2025, choose the pair with the highest Sharpe ratio over the earlier years, and trade it that year.
- The random-timing benchmark: 500 random long-or-flat paths per cell with the same time in the market and holding period.

## Results

### AAPL 20/50

I started with just AAPL. Every trade costs 5 bps, and while the strategy is out of the stock the cash earns the 13-week T-bill rate.

| | CAGR | Max drawdown | Sharpe |
|---|---|---|---|
| Buy-and-hold | 31.04% | -33.36% | 0.94 |
| Strategy | 18.78% | -28.36% | 0.78 |

Buy-and-hold won on return and on Sharpe. The strategy made 18 round-trip trades, plus one that was still open when the data ends. It spent about 65% of the time in the market. I wanted to know if fees were why it lost, so in `1_AAPL_Backtest.ipynb` I ran it with and without costs. Costs only took about 1.9% off the cumulative return, which is a small part of the gap. Most of the gap is from sitting in cash on days when AAPL kept going up.

![AAPL strategy vs buy-and-hold](Images/equity_curve.png)

The plot is what 1 dollar turns into with each one, 2019 to 2025.

My original notebook (it's in `archive/`) said 31.06% and 18.81%. The numbers now are a tiny bit lower because I fixed a few small bugs in `backtest.py`. The CAGR was counting one day too few, and on the strategy side the position now starts flat and both curves cover the same dates.

Everything runs off the price files in `data/`, which I downloaded on 2026-09-02, so rerunning it gives the same numbers.

### The sweep

So was it just AAPL? To find out I ran the exact same backtest on 29 tickers and 19 short/long window pairs, which is 551 cells. It wasn't just AAPL.

- The strategy beat buy-and-hold on CAGR in 7.3% of cells, and on Sharpe in 9.4%.
- AAPL's 20/50 is at about the 17th percentile of the edge (strategy CAGR minus buy-and-hold CAGR), so it's worse than about 82% of the cells.
- I bootstrapped the mean edge across tickers and the 95% interval is -9.4% to -6.2%. All of it is below zero.

Boeing (BA) is the odd one, beating buy-and-hold in 63% of its parameter combinations. I have not checked why Boeing is different, and with 551 cells you'd expect a fluke or two just by chance anyway (that's the multiple-testing point in "What's next"). Exxon (XOM) wins in 42% and Wells Fargo (WFC) in 26%. Every other ticker, AAPL included, wins in 16% of its combinations or fewer, and 20 of the 29 tickers never beat buy-and-hold in a single one of their 19 combinations.

So from 2019 to 2025, with these tickers, it gives up return on AAPL and pretty much everywhere else too. It does cut the risk a little. Its max drawdown is smaller than buy-and-hold's in 70.8% of the 551 cells, and its Sharpe ratio is above zero in 67.9%. The distribution plots, the heatmap and the win rate for each ticker are in `2_Sweep_Analysis.ipynb`.

![Mean edge across the parameter grid](Images/heatmap.png)

Each square is the mean edge over the 29 tickers for one short and long window pair.

One thing bugged me about all this. The main run fills every trade at the close of the signal day, but that close is the same price the signal is worked out from, so you couldn't really get it with a real order. So `sweep_next_close.py` runs the whole sweep again with each trade filled at the next day's close and saves it to `results/sweep_results_next_close.csv`. For AAPL 20/50 the strategy CAGR goes from 18.78% to 20.45%, the Sharpe ratio from 0.78 to 0.83 and the max drawdown from -28.36% to -23.21%. Buy-and-hold stays at 31.04% CAGR. Over all 551 cells it beats buy-and-hold on CAGR in 6.9% of cells (7.3% in the main run) and on Sharpe in 10.3% (9.4%), and 19 of the 29 tickers never beat buy-and-hold on CAGR (20 in the main run). Both shares move by less than 2 percentage points, so the answer doesn't change. I only have daily closes, so I couldn't try a fill at the next day's open.

### Walk-forward

The sweep has a hindsight problem. If you look at every window pair and then point at the best one, you're using data nobody would have had at the time. The walk-forward test and the random timing test below came later, and I wrote the plan for both in `UPGRADE_PLAN.md` before I ran either of them.

For each ticker and each year Y from 2021 to 2025, I take the window pair with the best Sharpe ratio (excess over T-bills) from 2020-01-01 to the end of year Y-1, and trade that pair during year Y. So the test days are 2021 to 2025. The table is the median over the 29 tickers, from `results/walkforward_by_ticker.csv`. The hindsight row is the pair with the best CAGR over the test days. I didn't save its Sharpe ratio or drawdown.

| Strategy | Median CAGR | Median Sharpe | Median max drawdown |
|---|---|---|---|
| Walk-forward | 3.57% | 0.18 | -36.30% |
| Buy-and-hold | 14.40% | 0.50 | -31.77% |
| Fixed 20/50 | 3.40% | 0.11 | -33.81% |
| Hindsight best pair | 9.89% | not recorded | not recorded |

Walk-forward beats buy-and-hold on Sharpe ratio for 3 of 29 tickers (two-sided sign test, p = 1.5e-05), on CAGR for 2 of 29, and on maximum drawdown for 11 of 29. Against the fixed 20/50 pair it's about a coin flip, winning on CAGR for 16 tickers and on Sharpe for 16. The median difference in CAGR against buy-and-hold is -9.42 percentage points, and in Sharpe ratio -0.34. The median CAGR gap to the hindsight best pair is -7.03 percentage points, so picking the pair with hindsight makes the sweep look a lot better than it really is. And even the hindsight best pair has a median CAGR (9.89%) below buy-and-hold (14.40%). The summary is in `results/walkforward_summary.json`, and the pair it picked each year is in `results/walkforward_choices.csv`.

On AAPL the walk-forward strategy has a CAGR of 0.29%, a Sharpe ratio of -0.05 and a maximum drawdown of -33.08%. Buy-and-hold over the same days has 16.12%, 0.56 and -33.36%. The fixed 20/50 pair has 5.71%, 0.22 and -28.36%. The chosen pair changed 3 times in the 4 year-to-year steps, so it hardly ever kept the same one.

![Walk-forward CAGR minus buy-and-hold per ticker](Images/walkforward.png)

Each bar is one ticker's walk-forward CAGR minus its buy-and-hold CAGR, sorted. 27 of the 29 bars are below zero, so only 2 tickers come out ahead.

### Against random timing

The last thing I wanted to know was whether the crossover signal does anything at all, or if it's just losing because it sits out part of the time. For each of the 551 cells I made 500 random long-or-flat paths with a two-state Markov chain, set up so they have the same share of days in the market and the same average holding period as the strategy. They pay the same 5 bps cost and earn the same cash rate. Then I checked where the strategy's CAGR ranks among the 500 random CAGRs. If the signal adds nothing, those percentiles should be spread evenly from 0 to 100 with a median around 50. A pile near 100 would mean the signal helps. A pile near 0 means it's worse than random.

All 551 cells were used and none was skipped. The median CAGR percentile is 20.0. In 16.0% of cells the percentile is above 50, in 0.0% above 95 and in 20.5% below 5. The median Sharpe percentile is 19.0. For AAPL 20/50 the CAGR percentile is 42.4, which is better than the typical cell but still under 50. The numbers are in `results/random_benchmark_summary.json` and `results/random_benchmark.csv`.

![Percentile of the strategy CAGR among random paths](Images/random_percentiles.png)

The histogram is nowhere near flat. Most cells sit at low percentiles. The dashed line is the count you'd expect in each 5-point bin if the percentiles were spread evenly. So most of the time the strategy does worse than random timing with the same time in the market. I don't know why yet. Splitting the random paths by year would help, to see which years its entries and exits cost it the most.

## Limits

The big one is survivorship bias. The 29 tickers are big liquid stocks that are still listed today, so anything that went bankrupt, got delisted or got bought out between 2019 and 2025 isn't in there. That probably makes the strategy look worse against buy-and-hold. Buy-and-hold rides a collapsing stock all the way down, but a crossover gets out partway through the fall, so the stocks I left out are the ones where the strategy would have helped most. I haven't measured by how much.

It's also all one window, 2019 to 2025, which was a strong bull run for US large caps. I can't say much about how it would do in a flat or falling market.

Smaller stuff:

- Long or flat only. No shorting, and it puts all the money in on every trade.
- Costs are a flat 5 bps a trade, with no slippage or bid-ask spread.
- Trades fill at the close of the signal day. The next-day fill in the sweep part is my only check on that.
- The walk-forward only has 5 test years, and the first pick comes from just one year of data (2020).
- The random paths match how much time the strategy spends in the market and how long it holds, but not when it trades.
- Cash earns the 13-week T-bill rate, or a flat 4% a year if that download fails. The T-bill file is saved in `data/`, so a rerun doesn't hit the fallback.

## How to run

All the prices and T-bill rates are saved in `data/`, so this runs offline. I used Python 3.12 on my Mac.

```
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
python sweep.py
python sweep_next_close.py
python walkforward.py
python random_benchmark.py
python check_consistency.py
```

There are 26 tests, and `check_consistency.py` checks the numbers in this README against `results/`. After that, open the two notebooks and run all the cells. If you delete `data/` or pass `refresh=True`, it downloads fresh prices and the numbers will change. The old notebook in `archive/` downloads its own prices, so I don't rerun it.

About the data: prices are from yfinance with `auto_adjust=True`, and I use the adjusted close. The window is 2019-01-01 up to but not including 2026-01-01. The 29 tickers are in `sweep.py` (28 stocks plus SPY): KO, PG, WMT, PEP, COST, XOM, CVX, COP, JPM, BAC, WFC, GS, JNJ, UNH, PFE, ABBV, BA, CAT, HON, UPS, NEE, DUK, SO, LIN, APD, FCX, AAPL, MSFT and SPY. The cash rate is the 13-week T-bill series `^IRX`, which `backtest.py` divides by 100 and by 252 to get a daily rate.

## Files

The backtest itself is in `backtest.py` and the scripts above write to `results/` and `Images/`. Tests are in `tests/`, and `UPGRADE_PLAN.md` is the plan I wrote before the walk-forward and random tests.

## What's next

- Correct for multiple testing. I tested 551 cells, so a few will look good just by luck. Boeing is the first one I'd check before believing it.
- Try combining signals, like adding RSI. Every indicator brings more parameters to tune though, and they tend to move together, so it would have to beat the extra overfitting.
- Position sizing. Right now it's all in or all out. It could scale with how strong the signal is, or with volatility.
- Use a universe that includes delisted stocks, to get rid of the survivorship bias. I don't have that data.
- Split the random-timing results by year, to see where the entries and exits hurt the most.
- Maybe machine learning at some point, but a few thousand days of 29 stocks that mostly move together isn't much to learn from. If I try it, it'd be a few of the signals I already have, under walk-forward.

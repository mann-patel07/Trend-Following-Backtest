# Crossover backtest. Started as cells in archive/archive_original_v1.ipynb,
# pulled out here so the sweep and the notebooks share one copy.

import os
import warnings

import pandas as pd
import yfinance as yf


def load_prices(ticker, start, end, cache_dir="data", refresh=False):
    # cached so re-runs give the same numbers even if yfinance revises history
    os.makedirs(cache_dir, exist_ok=True)
    cache_path = os.path.join(cache_dir, f"{ticker}_{start}_{end}.csv")

    if os.path.exists(cache_path) and not refresh:
        cached = pd.read_csv(cache_path, index_col=0, parse_dates=True)
        return cached["Close"]

    raw = yf.download(ticker, start=start, end=end, auto_adjust=True, progress=False)
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = raw.columns.droplevel(1)

    prices = raw["Close"].rename("Close")
    prices.to_csv(cache_path)
    return prices


def load_risk_free(index, cache_dir="data", refresh=False):
    # ^IRX is quoted in percent per year. Falls back to flat 4% if the download
    # is broken or empty (same as v1). An empty download is never cached.
    os.makedirs(cache_dir, exist_ok=True)
    start = index.min().strftime("%Y-%m-%d")
    end = index.max().strftime("%Y-%m-%d")
    cache_path = os.path.join(cache_dir, f"IRX_{start}_{end}.csv")
    flat = pd.Series(0.04 / 252, index=index)

    if os.path.exists(cache_path) and not refresh:
        try:
            irx_close = pd.read_csv(cache_path, index_col=0, parse_dates=True)["Close"]
        except Exception as e:
            warnings.warn(f"cached T-bill file could not be read ({e}), falling back to flat 4% annual rate")
            return flat
        if irx_close.dropna().empty:
            warnings.warn("cached T-bill file has no usable values, falling back to flat 4% annual rate")
            return flat
    else:
        try:
            irx = yf.download("^IRX", start=start, end=end, auto_adjust=True, progress=False)
            if isinstance(irx.columns, pd.MultiIndex):
                irx.columns = irx.columns.droplevel(1)
            if irx.empty or "Close" not in irx.columns or irx["Close"].dropna().empty:
                warnings.warn("T-bill download returned no usable values, falling back to flat 4% annual rate")
                return flat
            irx_close = irx["Close"].rename("Close")
            irx_close.to_csv(cache_path)
        except Exception as e:
            warnings.warn(f"T-bill download failed ({e}), falling back to flat 4% annual rate")
            return flat

    rf_annual = irx_close.reindex(index).ffill() / 100
    n_missing = int(rf_annual.isna().sum())
    if n_missing:
        rf_annual = rf_annual.bfill()
        if rf_annual.isna().any():
            warnings.warn("T-bill rates do not overlap the dates, falling back to flat 4% annual rate")
            return flat
        warnings.warn(f"{n_missing} days at the start had no T-bill rate and were filled with the first available rate")
    return rf_annual / 252


def backtest(prices, short, long, cost_bps=5.0, rf_daily=None, lag=1):
    # lag=1: trade at the close the signal was computed from (what v1 did).
    # lag=2: trade at the next close, which is what you could actually get.
    if short >= long:
        raise ValueError(f"short window ({short}) must be < long window ({long})")
    if not isinstance(lag, int) or isinstance(lag, bool) or lag < 1:
        raise ValueError(f"lag ({lag!r}) must be an integer of 1 or more")

    df = pd.DataFrame(index=prices.index)
    df["close"] = prices
    df["sma_short"] = prices.rolling(window=short).mean()
    df["sma_long"] = prices.rolling(window=long).mean()
    df["signal"] = (df["sma_short"] > df["sma_long"]).astype(int)
    df["ret"] = prices.pct_change()

    # drop the warm-up so buy-and-hold and the strategy start on the same day
    df = df.dropna(subset=["sma_long"]).copy()

    if rf_daily is None:
        rf_daily = pd.Series(0.04 / 252, index=df.index)
    rf_daily = rf_daily.reindex(df.index).ffill()

    # first row has nothing to shift from, so it starts flat and earns cash
    df["position"] = df["signal"].shift(lag).fillna(0)
    turnover = df["position"].diff().abs().fillna(0)

    gross_strat_ret = df["ret"] * df["position"] + rf_daily * (1 - df["position"])
    cost = turnover * (cost_bps / 1e4)
    df["strat_ret"] = gross_strat_ret - cost

    df["equity_bh"] = (1 + df["ret"]).cumprod()
    df["equity_strategy"] = (1 + df["strat_ret"]).cumprod()

    return df


def max_drawdown(cumulative_returns):
    # clip at 1.0 so losing money in the first few days still counts as a drawdown
    peak = cumulative_returns.cummax().clip(lower=1.0)
    drawdown = (cumulative_returns - peak) / peak
    return drawdown, drawdown.min()


def cagr(cumulative_returns, periods_per_year=252):
    # v1 used count() - 1 here, one day short, which is why it said 31.06% instead of 31.04%
    n_returns = cumulative_returns.count()
    n_years = n_returns / periods_per_year
    return cumulative_returns.iloc[-1] ** (1 / n_years) - 1


def sharpe(daily_returns, rf_daily, periods_per_year=252):
    excess = daily_returns - rf_daily
    return (excess.mean() / excess.std()) * (periods_per_year ** 0.5)


def summarize(equity, returns, rf_daily_series):
    dd_series, dd = max_drawdown(equity)
    return {
        "CAGR": cagr(equity),
        "Sharpe": sharpe(returns, rf_daily_series),
        "MaxDrawdown": dd,
        "FinalMultiple": equity.iloc[-1],
        "DrawdownSeries": dd_series,
    }


def trade_stats(position):
    turnover = position.diff().abs().fillna(0)
    round_trip_trades = turnover.sum() / 2
    pct_days_in_market = position.mean() * 100
    entries = ((position == 1) & (position.shift(1) == 0)).sum()
    avg_holding_days = position.sum() / entries if entries > 0 else float("nan")
    return {
        "RoundTripTrades": round_trip_trades,
        "AvgHoldingDays": avg_holding_days,
        "PctDaysInMarket": pct_days_in_market,
    }

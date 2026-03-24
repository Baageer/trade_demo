"""
Turtle Trading System implementation using akshare for data.

Features:
- Fetches daily OHLCV with akshare
- Calculates Donchian channels (20 & 55), ATR (20) as N
- Entry signals: 20-day breakouts (System 1) and 55-day breakouts (System 2)
- Exit signals: 10-day / 20-day breakouts (System 1 / 2)
- Volatility-based position sizing using N and risk_per_trade (fraction of equity)
- Pyramiding: add units every 0.5 * N up to max_units
- Basic backtester that simulates trades and equity curve

Notes:
- This is an educational implementation. Adjust slippage, commission, contract sizing
  and exchange-specific details for production use.
- akshare symbols differ by market; for Chinese A-shares use e.g. 'sh600000' or 'sz000001'.

Requirements:
- pip install akshare pandas numpy matplotlib

Usage example at bottom.
"""

import math
import pandas as pd
import numpy as np
import akshare as ak
from datetime import datetime


def fetch_daily(symbol: str, start: str = None, end: str = None) -> pd.DataFrame:
    """Fetch daily OHLCV using akshare.

    symbol: e.g. 'sh600519' or 'sz000001' for Chinese stocks. For futures/forex use
    the corresponding akshare API and adjust parsing.

    start,end: 'YYYY-MM-DD' strings (optional)
    """
    # akshare has different methods for different markets. For Chinese A shares:
    df = ak.stock_zh_a_hist(symbol=symbol, period="daily", start_date=start or "", end_date=end or "", adjust="")
    # akshare returns columns like 日期, 开盘, 收盘, 最高, 最低, 成交量, 成交额, 换手率
    if df.empty:
        raise ValueError(f"No data returned for {symbol}")
    df = df.rename(columns={
        "日期": "date",
        "开盘": "open",
        "收盘": "close",
        "最高": "high",
        "最低": "low",
        "成交量": "volume"
    })
    df = df[["date", "open", "high", "low", "close", "volume"]]
    df['date'] = pd.to_datetime(df['date'])
    df = df.sort_values('date').reset_index(drop=True)
    return df


def compute_indicators(df: pd.DataFrame, atr_window: int = 20) -> pd.DataFrame:
    """Compute ATR (N) and Donchian channels for turtle rules."""
    df = df.copy()
    # True Range
    df['previous_close'] = df['close'].shift(1)
    df['tr1'] = df['high'] - df['low']
    df['tr2'] = (df['high'] - df['previous_close']).abs()
    df['tr3'] = (df['low'] - df['previous_close']).abs()
    df['tr'] = df[['tr1', 'tr2', 'tr3']].max(axis=1)
    # ATR as rolling mean of TR (simple) - turtles used a 20-day N (some variants used EMA)
    df['N'] = df['tr'].rolling(atr_window, min_periods=1).mean()

    # Donchian channels
    df['donchian_20_high'] = df['high'].rolling(20, min_periods=1).max().shift(1)
    df['donchian_20_low'] = df['low'].rolling(20, min_periods=1).min().shift(1)
    df['donchian_55_high'] = df['high'].rolling(55, min_periods=1).max().shift(1)
    df['donchian_55_low'] = df['low'].rolling(55, min_periods=1).min().shift(1)
    df['donchian_10_low'] = df['low'].rolling(10, min_periods=1).min().shift(1)
    df['donchian_20_low_exit'] = df['low'].rolling(20, min_periods=1).min().shift(1)
    df['donchian_10_high_exit'] = df['high'].rolling(10, min_periods=1).max().shift(1)

    # cleanup
    df = df.drop(columns=[c for c in df.columns if c.startswith('tr') or c == 'previous_close'])
    return df


class TurtleBacktester:
    def __init__(self, df: pd.DataFrame, initial_equity: float = 100000.0,
                 risk_per_trade: float = 0.01, max_units: int = 4,
                 pyramiding_unit_distance: float = 0.5, sl_multiplier: float = 2.0,
                 commission_per_trade: float = 0.0, slippage: float = 0.0):
        """Simple backtester for turtle rules.

        - df: must contain date, open, high, low, close, N and Donchian columns.
        - risk_per_trade: fraction of equity risked on initial unit (e.g. 0.01 = 1%).
        - max_units: maximum number of units (initial + pyramids).
        - pyramiding_unit_distance: distance in N between pyramid entries (0.5 => 0.5*N).
        - sl_multiplier: initial stop at sl_multiplier * N from entry.
        """
        self.df = df.reset_index(drop=True).copy()
        self.initial_equity = initial_equity
        self.equity = initial_equity
        self.risk_per_trade = risk_per_trade
        self.max_units = max_units
        self.pyramiding_unit_distance = pyramiding_unit_distance
        self.sl_multiplier = sl_multiplier
        self.commission_per_trade = commission_per_trade
        self.slippage = slippage

        # trade state
        self.position = 0  # positive for long, negative for short
        self.entry_price = 0.0
        self.unit_size = 0  # shares per unit for pyramid
        self.units = 0
        self.avg_price = 0.0
        self.stop_price = None
        self.trades = []  # list of trade dicts
        self.equity_curve = []

    def _calc_unit_shares(self, price, N):
        """Calculate number of shares for one unit using risk and N.
        shares = floor((equity * risk_per_trade) / (N * price))
        """
        if N <= 0 or price <= 0:
            return 0
        risk_amount = self.equity * self.risk_per_trade
        shares = math.floor(risk_amount / (N * price))
        return max(shares, 0)

    def run(self):
        for idx, row in self.df.iterrows():
            date = row['date']
            price_open = row['open']
            high = row['high']
            low = row['low']
            close = row['close']
            N = row.get('N', np.nan)

            # maintain equity curve
            self.equity_curve.append({'date': date, 'equity': self.equity})

            # Skip if N missing
            if np.isnan(N) or N <= 0:
                continue

            # Generate signals
            long_entry_20 = close > row.get('donchian_20_high', np.nan)
            long_entry_55 = close > row.get('donchian_55_high', np.nan)
            short_entry_20 = close < row.get('donchian_20_low', np.nan)
            short_entry_55 = close < row.get('donchian_55_low', np.nan)

            long_exit_10 = close < row.get('donchian_10_low', np.nan)
            long_exit_20 = close < row.get('donchian_20_low_exit', np.nan)
            short_exit_10 = close > row.get('donchian_10_high_exit', np.nan)
            short_exit_20 = close > row.get('donchian_20_low_exit', np.nan)  # reused

            # If no position, try to enter (System 1 has priority in this simple impl)
            if self.position == 0:
                # try long 20
                if long_entry_20:
                    self._enter_long(price_open, N, date, system='20')
                    continue
                if short_entry_20:
                    self._enter_short(price_open, N, date, system='20')
                    continue
                # try longer system
                if long_entry_55:
                    self._enter_long(price_open, N, date, system='55')
                    continue
                if short_entry_55:
                    self._enter_short(price_open, N, date, system='55')
                    continue

            # If long position:
            if self.position > 0:
                # check unit pyramiding: add if price has risen by 0.5N from last add price
                # We'll use avg_price and units to determine next add level
                next_add_price = self.avg_price + self.pyramiding_unit_distance * N * (self.units)
                # Note: a more formal implementation uses last_add_price rather than avg_price.
                if self.units < self.max_units and high >= next_add_price:
                    self._add_unit_long(next_add_price, N, date)

                # check stops/exits
                # stop_price maintained as trailing stop (initial = entry - sl_multiplier*N)
                if low <= self.stop_price:
                    self._exit_all(self.stop_price + self.slippage, date, reason='stop')
                    continue
                # system-based exit (10-day low for system1; 20-day low for system2)
                if long_exit_10 or long_exit_20:
                    self._exit_all(price_open, date, reason='donchian_exit')
                    continue

            # If short position:
            if self.position < 0:
                next_add_price = self.avg_price - self.pyramiding_unit_distance * N * (self.units)
                if self.units < self.max_units and low <= next_add_price:
                    self._add_unit_short(next_add_price, N, date)

                if high >= self.stop_price:
                    self._exit_all(self.stop_price - self.slippage, date, reason='stop')
                    continue
                if short_exit_10 or short_exit_20:
                    self._exit_all(price_open, date, reason='donchian_exit')
                    continue

        # finalize
        return pd.DataFrame(self.trades), pd.DataFrame(self.equity_curve)

    def _enter_long(self, price, N, date, system='20'):
        shares = self._calc_unit_shares(price, N)
        if shares <= 0:
            return
        cost = shares * price + self.commission_per_trade + self.slippage
        # open position
        self.position = shares
        self.units = 1
        self.unit_size = shares
        self.entry_price = price
        self.avg_price = price
        self.stop_price = price - self.sl_multiplier * N
        self.equity -= cost
        self.trades.append({
            'date': date, 'type': 'enter_long', 'price': price, 'shares': shares,
            'N': N, 'system': system, 'equity': self.equity
        })

    def _enter_short(self, price, N, date, system='20'):
        shares = self._calc_unit_shares(price, N)
        if shares <= 0:
            return
        proceeds = shares * price - self.commission_per_trade - self.slippage
        self.position = -shares
        self.units = 1
        self.unit_size = shares
        self.entry_price = price
        self.avg_price = price
        self.stop_price = price + self.sl_multiplier * N
        self.equity += proceeds
        self.trades.append({
            'date': date, 'type': 'enter_short', 'price': price, 'shares': shares,
            'N': N, 'system': system, 'equity': self.equity
        })

    def _add_unit_long(self, price, N, date):
        # add another unit at `price`
        shares = self.unit_size
        cost = shares * price + self.commission_per_trade + self.slippage
        total_shares_before = abs(self.position)
        total_value_before = total_shares_before * self.avg_price
        # update position
        self.position += shares
        self.units += 1
        # update avg price
        total_value_after = total_value_before + shares * price
        self.avg_price = total_value_after / abs(self.position)
        # update stop using trailing stop logic (simple: avg_price - sl_mult*N)
        self.stop_price = self.avg_price - self.sl_multiplier * N
        self.equity -= cost
        self.trades.append({
            'date': date, 'type': 'add_long', 'price': price, 'shares': shares,
            'units': self.units, 'N': N, 'equity': self.equity
        })

    def _add_unit_short(self, price, N, date):
        shares = self.unit_size
        proceeds = shares * price - self.commission_per_trade - self.slippage
        total_shares_before = abs(self.position)
        total_value_before = total_shares_before * self.avg_price
        self.position -= shares
        self.units += 1
        total_value_after = total_value_before + shares * price
        self.avg_price = total_value_after / abs(self.position)
        self.stop_price = self.avg_price + self.sl_multiplier * N
        self.equity += proceeds
        self.trades.append({
            'date': date, 'type': 'add_short', 'price': price, 'shares': shares,
            'units': self.units, 'N': N, 'equity': self.equity
        })

    def _exit_all(self, price, date, reason='exit'):
        # close entire position at `price`
        if self.position == 0:
            return
        pnl = -self.position * price  # because position positive -> use -pos*price? We'll compute properly
        # compute P&L as (sell - buy) * shares
        if self.position > 0:
            proceeds = self.position * price - self.commission_per_trade - self.slippage
            cost_basis = self.position * self.avg_price
            realized = proceeds - cost_basis
            self.equity += proceeds
        else:
            # short: we buy back
            cost = abs(self.position) * price + self.commission_per_trade + self.slippage
            proceeds_from_initial = abs(self.position) * self.avg_price
            realized = proceeds_from_initial - cost
            # when we first entered a short we added proceeds to equity; now we remove cost
            self.equity -= cost
            # but to keep P&L accounting consistent, add realized
            self.equity += realized

        self.trades.append({
            'date': date, 'type': reason, 'price': price, 'shares': abs(self.position),
            'units': self.units, 'avg_price': self.avg_price, 'equity': self.equity
        })

        # reset position
        self.position = 0
        self.entry_price = 0.0
        self.unit_size = 0
        self.units = 0
        self.avg_price = 0.0
        self.stop_price = None


if __name__ == '__main__':
    # Example usage
    symbol = input("输入 akshare 符号 (例如 sh600519 或 sz000001): ")
    start = input("开始日期 (YYYY-MM-DD，留空为默认): ") or None
    end = input("结束日期 (YYYY-MM-DD，留空为默认): ") or None

    print("Fetching data...")
    df = fetch_daily(symbol=symbol, start=start, end=end)
    print(f"{len(df)} rows fetched from {df['date'].min().date()} to {df['date'].max().date()}")

    df = compute_indicators(df)

    bt = TurtleBacktester(df, initial_equity=100000.0, risk_per_trade=0.01,
                          max_units=4, pyramiding_unit_distance=0.5, sl_multiplier=2.0,
                          commission_per_trade=0.0, slippage=0.0)

    trades_df, equity_curve_df = bt.run()

    print('\nTrades:')
    print(trades_df.tail(20))

    print('\nEquity curve sample:')
    print(equity_curve_df.tail(10))

    # Save outputs
    trades_df.to_csv('turtle_trades.csv', index=False)
    equity_curve_df.to_csv('turtle_equity_curve.csv', index=False)
    print('\nSaved turtle_trades.csv and turtle_equity_curve.csv')

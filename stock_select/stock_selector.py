import time
import pandas as pd
import numpy as np
import os
from tqdm import tqdm
import tushare as ts
from stop_config import StopConfig

class StockSelector:
    """
    股票选股器
    基于周线数据判断趋势，基于日线数据判断入场时机
    """
    
    def __init__(self, code_list=None, date_start=None, date_end=None, 
                 data_savedir="./data/"):
        """
        初始化选股器
        
        Args:
            code_list: 股票代码列表
            date_start: 开始日期
            date_end: 结束日期
            data_savedir: 数据保存目录
        """
        self.code_list = code_list or self._get_default_code_list()
        self.date_start = date_start or '2023-01-01'
        self.date_end = date_end or '2024-01-01'
        self.data_savedir = data_savedir
        self._init_tushare()
        self._ensure_dir()
    
    def _init_tushare(self):
        """初始化tushare"""
        try:
            with open('../tstoken.txt', 'r') as f:
                tstoken = f.readline().strip()
            ts.set_token(tstoken)
            self.pro = ts.pro_api()
        except Exception as e:
            print(f"Tushare初始化失败: {e}")
            self.pro = None
    
    def _ensure_dir(self):
        """确保数据目录存在"""
        if not os.path.exists(self.data_savedir):
            os.makedirs(self.data_savedir)
        if not os.path.exists(os.path.join(self.data_savedir, 'daily')):
            os.makedirs(os.path.join(self.data_savedir, 'daily'))
        if not os.path.exists(os.path.join(self.data_savedir, 'weekly')):
            os.makedirs(os.path.join(self.data_savedir, 'weekly'))
    
    def _get_default_code_list(self):
        """获取默认股票列表（沪深300成分股）"""
        try:
            # 读取HS300.txt文件
            with open('../HS300.txt', 'r') as f:
                lines = f.readlines()
                codes = [line.strip() for line in lines]
                return [code + ('.SH' if code.startswith('6') else '.SZ') for code in codes]
        except Exception:
            # 备用方案
            return [
                "600036.SH", "600519.SH", "601318.SH", "601398.SH", "601888.SH",
                "000001.SZ", "000333.SZ", "000858.SZ", "002594.SZ", "300750.SZ",
                "600028.SH", "600031.SH", "600048.SH", "600104.SH", "600196.SH",
                "600276.SH", "600585.SH", "600703.SH", "600837.SH", "601111.SH",
                "601166.SH", "601186.SH", "601211.SH", "601288.SH", "601328.SH",
                "601336.SH", "601601.SH", "601628.SH", "601668.SH", "601688.SH"
            ]
    
    def get_daily_data(self, ts_code):
        """
        获取日线数据
        
        Args:
            ts_code: 股票代码
            
        Returns:
            DataFrame: 日线数据
        """
        save_path = os.path.join(self.data_savedir, 'daily', f"{ts_code}_{self.date_start}_{self.date_end}.csv")
        
        if os.path.exists(save_path):
            try:
                df = pd.read_csv(save_path, index_col=0)
                df['trade_date'] = pd.to_datetime(df['trade_date'])
                return df
            except Exception:
                pass
        
        if not self.pro:
            return None
        
        try:
            df = self.pro.daily(
                ts_code=ts_code, 
                start_date=self.date_start.replace('-', ''), 
                end_date=self.date_end.replace('-', '')
            )
            if not df.empty:
                df['trade_date'] = pd.to_datetime(df['trade_date'])
                df = df.sort_values('trade_date')
                df.to_csv(save_path)
            time.sleep(1)
            return df
        except Exception as e:
            print(f"获取{ts_code}日线数据失败: {e}")
            return None
    
    def get_weekly_data(self, ts_code):
        """
        获取周线数据
        
        Args:
            ts_code: 股票代码
            
        Returns:
            DataFrame: 周线数据
        """
        save_path = os.path.join(self.data_savedir, 'weekly', f"{ts_code}_{self.date_start}_{self.date_end}.csv")
        
        if os.path.exists(save_path):
            try:
                df = pd.read_csv(save_path, index_col=0)
                df['trade_date'] = pd.to_datetime(df['trade_date'])
                return df
            except Exception:
                pass
        
        if not self.pro:
            return None
        
        try:
            df = self.pro.weekly(
                ts_code=ts_code, 
                start_date=self.date_start.replace('-', ''), 
                end_date=self.date_end.replace('-', '')
            )
            if not df.empty:
                df['trade_date'] = pd.to_datetime(df['trade_date'])
                df = df.sort_values('trade_date')
                df.to_csv(save_path)

            return df
        except Exception as e:
            print(f"获取{ts_code}周线数据失败: {e}")
            return None
    
    def calculate_indicators(self, df, freq='daily'):
        """
        计算技术指标
        
        Args:
            df: DataFrame，包含OHLC数据
            freq: 频率，'daily'或'weekly'
            
        Returns:
            DataFrame: 带指标的DataFrame
        """
        if df is None or df.empty:
            return df
        
        df = df.copy()
        
        # 计算MA均线
        df['MA10'] = df['close'].rolling(window=10).mean()
        df['MA20'] = df['close'].rolling(window=20).mean()
        df['MA50'] = df['close'].rolling(window=50).mean()
        
        # 计算MACD
        exp1 = df['close'].ewm(span=12, adjust=False).mean()
        exp2 = df['close'].ewm(span=26, adjust=False).mean()
        df['MACD'] = exp1 - exp2
        df['Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
        df['MACD_Hist'] = df['MACD'] - df['Signal']
        
        # 计算RSI
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))
        
        # 计算KDJ
        low = df['low'].rolling(window=9).min()
        high = df['high'].rolling(window=9).max()
        df['K'] = ((df['close'] - low) / (high - low)) * 100
        df['D'] = df['K'].rolling(window=3).mean()
        df['J'] = 3 * df['K'] - 2 * df['D']
        
        return df
    
    def judge_weekly_trend(self, weekly_df, index=-1):
        """
        基于周线判断趋势
        
        Args:
            weekly_df: 周线数据
            index: 要判断的周线索引，默认为-1（最新数据）
            
        Returns:
            dict: 趋势判断结果
        """
        if weekly_df is None or weekly_df.empty:
            return {'trend': 'unknown', 'score': 0}
        
        if index < 0:
            index = len(weekly_df) + index
        
        if index < 0 or index >= len(weekly_df):
            return {'trend': 'unknown', 'score': 0}
        
        latest = weekly_df.iloc[index]
        prev = weekly_df.iloc[index-1] if index > 0 else latest
        
        score = 0
        
        # 1. 均线系统
        if latest['MA10'] > latest['MA20'] > latest['MA50']:
            score += 30  # 多头排列
        elif latest['MA10'] < latest['MA20'] < latest['MA50']:
            score -= 30  # 空头排列
        
        # 2. MACD
        if latest['MACD'] > 0 and latest['MACD'] > latest['Signal']:
            score += 20  # MACD金叉且在零轴上
        elif latest['MACD'] < 0 and latest['MACD'] < latest['Signal']:
            score -= 20  # MACD死叉且在零轴下
        
        # 3. RSI
        if 50 < latest['RSI'] < 70:
            score += 10  # RSI在强势区域
        elif latest['RSI'] > 70:
            score -= 5  # RSI超买
        elif latest['RSI'] < 30:
            score -= 10  # RSI超卖
        
        # 4. 价格趋势
        if latest['close'] > prev['close']:
            score += 15  # 价格上涨
        elif latest['close'] < prev['close']:
            score -= 15  # 价格下跌
        
        # 5. 成交量
        # 只使用历史数据计算平均成交量
        historical_vol = weekly_df.iloc[:index+1]['vol']
        if len(historical_vol) > 1:
            if latest['vol'] > historical_vol.mean():
                score += 10  # 成交量放大
        
        # 判断趋势
        if score > 40:
            trend = 'strong_bull'
        elif score > 10:
            trend = 'bull'
        elif score > -10:
            trend = 'neutral'
        elif score > -40:
            trend = 'bear'
        else:
            trend = 'strong_bear'
        
        return {'trend': trend, 'score': score}
    
    def judge_daily_entry(self, daily_df, index=-1):
        """
        基于日线判断入场时机
        
        Args:
            daily_df: 日线数据
            index: 要判断的日线索引，默认为-1（最新数据）
            
        Returns:
            dict: 入场判断结果
        """
        if daily_df is None or daily_df.empty:
            return {'entry': False, 'score': 0, 'signal': None}
        
        if index < 0:
            index = len(daily_df) + index
        
        if index < 0 or index >= len(daily_df):
            return {'entry': False, 'score': 0, 'signal': None}
        
        latest = daily_df.iloc[index]
        prev = daily_df.iloc[index-1] if index > 0 else latest
        
        score = 0
        signal = None
        
        # 1. RSI
        if 30 < latest['RSI'] < 50:
            score += 20  # RSI在超卖区域回升
        elif latest['RSI'] < 30:
            score += 15  # RSI超卖
        
        # 2. MACD
        if latest['MACD'] > prev['MACD'] and latest['MACD'] < 0:
            score += 25  # MACD底背离
        if latest['MACD'] > latest['Signal'] and prev['MACD'] <= prev['Signal']:
            score += 30  # MACD金叉
            signal = 'macd_golden_cross'
        
        # 3. KDJ
        if latest['J'] > 0 and prev['J'] <= 0:
            score += 15  # KDJ金叉
        
        # 4. 价格形态
        if latest['close'] > latest['open'] and latest['close'] > prev['close']:
            score += 10  # 阳线
        if latest['close'] > latest['MA10']:
            score += 10  # 价格站上MA10
        
        # 5. 成交量
        # 只使用历史数据计算平均成交量
        historical_vol = daily_df.iloc[max(0, index-9):index+1]['vol']
        if len(historical_vol) > 1:
            if latest['vol'] > historical_vol.mean() * 1.5:
                score += 20  # 成交量明显放大
        
        entry = score > 50
        
        return {'entry': entry, 'score': score, 'signal': signal}
    
    def select_stocks(self, max_stocks=20, backtest=False):
        """
        选股主函数
        
        Args:
            max_stocks: 最大选股数量
            backtest: 是否进行回测，默认为False
            
        Returns:
            DataFrame: 选股结果
                - 非回测模式: 最新选股结果
                - 回测模式: 包含日期的历史选股结果
        """
        if not backtest:
            # 非回测模式，只返回最新结果
            results = []
            for ts_code in tqdm(self.code_list):
                try:
                    # 获取周线数据并计算指标
                    weekly_df = self.get_weekly_data(ts_code)
                    weekly_df = self.calculate_indicators(weekly_df, freq='weekly')
                    
                    # 判断周线趋势
                    weekly_trend = self.judge_weekly_trend(weekly_df)
                    
                    # 只有趋势向上的股票才进一步分析
                    if weekly_trend['trend'] in ['bull', 'strong_bull']:
                        # 获取日线数据并计算指标
                        daily_df = self.get_daily_data(ts_code)
                        daily_df = self.calculate_indicators(daily_df, freq='daily')
                        
                        # 判断日线入场时机
                        daily_entry = self.judge_daily_entry(daily_df)
                        
                        if daily_entry['entry']:
                            results.append({
                                'ts_code': ts_code,
                                'weekly_trend': weekly_trend['trend'],
                                'weekly_score': weekly_trend['score'],
                                'daily_score': daily_entry['score'],
                                'signal': daily_entry['signal'],
                                'total_score': weekly_trend['score'] + daily_entry['score'],
                                'latest_price': daily_df.iloc[-1]['close'] if daily_df is not None else None,
                                'latest_date': daily_df.iloc[-1]['trade_date'].strftime('%Y-%m-%d') if daily_df is not None else None
                            })
                except Exception as e:
                    print(f"处理{ts_code}时出错: {e}")
                    continue
            
            # 排序并返回结果
            if results:
                results_df = pd.DataFrame(results)
                results_df = results_df.sort_values('total_score', ascending=False)
                return results_df.head(max_stocks)
            else:
                return pd.DataFrame()
        else:
            # 回测模式，为每个历史周生成选股结果
            backtest_results = []
            
            for ts_code in tqdm(self.code_list):
                try:
                    # 获取周线数据并计算指标
                    weekly_df = self.get_weekly_data(ts_code)
                    if weekly_df is None or weekly_df.empty:
                        continue
                    
                    weekly_df = self.calculate_indicators(weekly_df, freq='weekly')
                    
                    # 获取日线数据并计算指标
                    daily_df = self.get_daily_data(ts_code)
                    if daily_df is None or daily_df.empty:
                        continue
                    
                    daily_df = self.calculate_indicators(daily_df, freq='daily')
                    
                    # 为每周数据判断趋势并寻找入场时机
                    for week_idx in range(len(weekly_df)):
                        # 判断周线趋势
                        weekly_trend = self.judge_weekly_trend(weekly_df, index=week_idx)
                        
                        # 只有趋势向上的股票才进一步分析
                        if weekly_trend['trend'] in ['bull', 'strong_bull']:
                            week_date = weekly_df.iloc[week_idx]['trade_date']
                            
                            # 找到对应周的日线数据
                            week_start = week_date - pd.Timedelta(days=6)
                            week_daily = daily_df[(daily_df['trade_date'] >= week_start) & 
                                                (daily_df['trade_date'] <= week_date)]
                            
                            # 为一周中的每一天判断入场时机
                            for day_idx in range(len(week_daily)):
                                daily_entry = self.judge_daily_entry(week_daily, index=day_idx)
                                
                                if daily_entry['entry']:
                                    backtest_results.append({
                                        'ts_code': ts_code,
                                        'trade_date': week_daily.iloc[day_idx]['trade_date'].strftime('%Y-%m-%d'),
                                        'weekly_trend': weekly_trend['trend'],
                                        'weekly_score': weekly_trend['score'],
                                        'daily_score': daily_entry['score'],
                                        'signal': daily_entry['signal'],
                                        'total_score': weekly_trend['score'] + daily_entry['score'],
                                        'entry_price': week_daily.iloc[day_idx]['close']
                                    })
                except Exception as e:
                    print(f"处理{ts_code}时出错: {e}")
                    continue
            
            # 按日期和分数排序，每个日期选择前N只股票
            if backtest_results:
                results_df = pd.DataFrame(backtest_results)
                results_df['trade_date'] = pd.to_datetime(results_df['trade_date'])
                
                # 按日期分组，每组选择前max_stocks只股票
                grouped = results_df.groupby('trade_date')
                backtest_final = []
                
                for date, group in grouped:
                    top_stocks = group.sort_values('total_score', ascending=False).head(max_stocks)
                    backtest_final.append(top_stocks)
                
                if backtest_final:
                    return pd.concat(backtest_final)
            
            return pd.DataFrame()
    
    
    
    
    
    def backtest_strategy(self, selected_stocks, initial_capital=100000, holding_days=20, stop_config=None):
        """
        回测选股策略
        
        Args:
            selected_stocks: 选中的股票列表
            initial_capital: 初始资金
            holding_days: 持有天数
            stop_config: 止盈止损配置
            
        Returns:
            dict: 回测结果
        """
        if selected_stocks.empty:
            return {'status': 'no_stocks'}
        
        # 准备数据
        if 'trade_date' not in selected_stocks.columns:
            # 非回测模式，添加默认交易日期
            selected_stocks['trade_date'] = selected_stocks['latest_date']
        
        # 转换日期格式
        selected_stocks['trade_date'] = pd.to_datetime(selected_stocks['trade_date'])
        
        # 按日期排序
        selected_stocks = selected_stocks.sort_values('trade_date')
        
        # 初始化回测记录
        backtest_record = BacktestRecord(initial_capital)
        
        # 收集所有股票代码
        all_stocks = selected_stocks['ts_code'].unique()
        
        # 获取所有股票的日线数据
        stock_data = {}
        for ts_code in all_stocks:
            daily_df = self.get_daily_data(ts_code)
            if daily_df is not None and not daily_df.empty:
                # 按日期排序
                daily_df = daily_df.sort_values('trade_date')
                # 创建日期到价格的映射
                price_map = {row['trade_date']: row['close'] for _, row in daily_df.iterrows()}
                stock_data[ts_code] = {
                    'df': daily_df,
                    'price_map': price_map,
                    'dates': sorted(price_map.keys())
                }
        
        # 获取所有交易日
        all_dates = set()
        for ts_code, data in stock_data.items():
            all_dates.update(data['dates'])
        all_dates = sorted(all_dates)
        
        # 按日期顺序处理
        for current_date in all_dates:
            # 1. 处理当日开仓信号
            day_signals = selected_stocks[selected_stocks['trade_date'] == current_date]
            
            for _, signal in day_signals.iterrows():
                ts_code = signal['ts_code']
                
                # 检查是否已有持仓
                if ts_code in backtest_record.positions:
                    continue  # 已有持仓，跳过开仓
                
                # 检查股票数据是否可用
                if ts_code not in stock_data:
                    continue
                
                # 检查当日价格是否可用
                if current_date not in stock_data[ts_code]['price_map']:
                    continue
                
                # 计算开仓数量
                entry_price = stock_data[ts_code]['price_map'][current_date]
                if entry_price <= 0:
                    continue
                
                # 计算可购买数量（使用当前资金的1/3，避免过度集中）
                available_capital = backtest_record.capital * 0.33
                quantity = int(available_capital / entry_price)
                
                if quantity <= 0:
                    continue
                
                # 计算实际花费
                cost = quantity * entry_price
                
                # 更新资金
                backtest_record.capital -= cost
                
                # 创建持仓记录
                position = Position(
                    ts_code=ts_code,
                    entry_date=current_date,
                    entry_price=entry_price,
                    quantity=quantity,
                    stop_config=stop_config
                )
                
                # 添加持仓
                backtest_record.add_position(position)
                
                # 记录开仓交易
                backtest_record.add_trade({
                    'ts_code': ts_code,
                    'date': current_date,
                    'type': 'buy',
                    'price': entry_price,
                    'quantity': quantity,
                    'cost': cost
                })
            
            # 2. 处理持仓更新和止盈止损
            positions_to_remove = []
            
            for ts_code, position in backtest_record.positions.items():
                # 检查股票数据是否可用
                if ts_code not in stock_data:
                    positions_to_remove.append(ts_code)
                    continue
                
                # 检查当日价格是否可用
                if current_date not in stock_data[ts_code]['price_map']:
                    continue
                
                # 更新持仓信息
                current_price = stock_data[ts_code]['price_map'][current_date]
                position.current_price = current_price
                position.highest_price = max(position.highest_price, current_price)
                position.hold_days += 1
                
                # 检查止盈条件
                if position.stop_config:
                    # 检查止盈
                    profit_trigger, profit_type = position.stop_config.check_profit_condition(
                        current_price, position.entry_price, position.highest_price, position.hold_days
                    )
                    
                    if profit_trigger:
                        # 止盈平仓
                        position.exit_date = current_date
                        position.exit_price = current_price
                        position.exit_reason = f'profit_{profit_type}'
                        position.returns = (current_price - position.entry_price) / position.entry_price
                        
                        # 计算收益
                        proceeds = position.quantity * current_price
                        backtest_record.capital += proceeds
                        
                        # 记录平仓交易
                        backtest_record.add_trade({
                            'ts_code': ts_code,
                            'date': current_date,
                            'type': 'sell',
                            'price': current_price,
                            'quantity': position.quantity,
                            'proceeds': proceeds,
                            'returns': position.returns,
                            'reason': position.exit_reason
                        })
                        
                        positions_to_remove.append(ts_code)
                        continue
                    
                    # 检查止损
                    # 检查止损
                    loss_trigger, loss_type = position.stop_config.check_loss_condition(
                        current_price, position.entry_price, position.highest_price, position.hold_days
                    )
                    
                    if loss_trigger:
                        # 止损平仓
                        position.exit_date = current_date
                        position.exit_price = current_price
                        position.exit_reason = f'loss_{loss_type}'
                        position.returns = (current_price - position.entry_price) / position.entry_price
                        
                        # 计算收益
                        proceeds = position.quantity * current_price
                        backtest_record.capital += proceeds
                        
                        # 记录平仓交易
                        backtest_record.add_trade({
                            'ts_code': ts_code,
                            'date': current_date,
                            'type': 'sell',
                            'price': current_price,
                            'quantity': position.quantity,
                            'proceeds': proceeds,
                            'returns': position.returns,
                            'reason': position.exit_reason
                        })
                        
                        positions_to_remove.append(ts_code)
                        continue
                
                # 检查持有天数
                if position.hold_days >= holding_days:
                    # 到期平仓
                    position.exit_date = current_date
                    position.exit_price = current_price
                    position.exit_reason = 'holding_days'
                    position.returns = (current_price - position.entry_price) / position.entry_price
                    
                    # 计算收益
                    proceeds = position.quantity * current_price
                    backtest_record.capital += proceeds
                    
                    # 记录平仓交易
                    backtest_record.add_trade({
                        'ts_code': ts_code,
                        'date': current_date,
                        'type': 'sell',
                        'price': current_price,
                        'quantity': position.quantity,
                        'proceeds': proceeds,
                        'returns': position.returns,
                        'reason': position.exit_reason
                    })
                    
                    positions_to_remove.append(ts_code)
                    continue
            
            # 移除需要平仓的持仓
            for ts_code in positions_to_remove:
                backtest_record.remove_position(ts_code)
            
            # 3. 计算当日资产和净值
            # 构建当日价格数据
            price_data = {}
            for ts_code in backtest_record.positions:
                if ts_code in stock_data and current_date in stock_data[ts_code]['price_map']:
                    price_data[ts_code] = stock_data[ts_code]['price_map'][current_date]
            
            # 计算总资产和净值
            total_asset = backtest_record.get_total_asset(price_data)
            equity = backtest_record.get_equity(price_data)
            
            # 记录每日信息
            backtest_record.add_daily_record(current_date, backtest_record.capital, total_asset, equity)
            backtest_record.add_equity_point(current_date, equity)
        
        # 4. 处理未平仓的持仓
        final_date = all_dates[-1] if all_dates else None
        
        if final_date:
            positions_to_remove = []
            
            for ts_code, position in backtest_record.positions.items():
                # 检查股票数据是否可用
                if ts_code not in stock_data or final_date not in stock_data[ts_code]['price_map']:
                    positions_to_remove.append(ts_code)
                    continue
                
                # 强制平仓
                current_price = stock_data[ts_code]['price_map'][final_date]
                position.exit_date = final_date
                position.exit_price = current_price
                position.exit_reason = 'final_close'
                position.returns = (current_price - position.entry_price) / position.entry_price
                
                # 计算收益
                proceeds = position.quantity * current_price
                backtest_record.capital += proceeds
                
                # 记录平仓交易
                backtest_record.add_trade({
                    'ts_code': ts_code,
                    'date': final_date,
                    'type': 'sell',
                    'price': current_price,
                    'quantity': position.quantity,
                    'proceeds': proceeds,
                    'returns': position.returns,
                    'reason': position.exit_reason
                })
                
                positions_to_remove.append(ts_code)
            
            # 移除持仓
            for ts_code in positions_to_remove:
                backtest_record.remove_position(ts_code)
            
            # 记录最终资产
            price_data = {}
            for ts_code in backtest_record.positions:
                if ts_code in stock_data and final_date in stock_data[ts_code]['price_map']:
                    price_data[ts_code] = stock_data[ts_code]['price_map'][final_date]
            
            total_asset = backtest_record.get_total_asset(price_data)
            equity = backtest_record.get_equity(price_data)
            backtest_record.add_daily_record(final_date, backtest_record.capital, total_asset, equity)
            backtest_record.add_equity_point(final_date, equity)
        
        # 5. 计算回测结果
        if backtest_record.trades:
            # 计算交易统计
            returns = [trade.get('returns', 0) for trade in backtest_record.trades if trade['type'] == 'sell']
            
            if returns:
                avg_return = np.mean(returns)
                win_rate = len([r for r in returns if r > 0]) / len(returns)
                max_return = max(returns)
                min_return = min(returns)
                total_return = (backtest_record.capital / backtest_record.initial_capital) - 1
                
                # 计算夏普比率（假设无风险利率为3%）
                risk_free_rate = 0.03
                if len(returns) > 1:
                    sharpe_ratio = (np.mean(returns) - risk_free_rate/252) / np.std(returns) * np.sqrt(252)
                else:
                    sharpe_ratio = 0
                
                # 计算最大回撤
                equity_values = [record['equity'] for record in backtest_record.equity_curve]
                max_equity = equity_values[0]
                max_drawdown = 0
                
                for equity in equity_values:
                    if equity > max_equity:
                        max_equity = equity
                    drawdown = (max_equity - equity) / max_equity
                    if drawdown > max_drawdown:
                        max_drawdown = drawdown
                
                # 计算交易统计
                buy_trades = len([t for t in backtest_record.trades if t['type'] == 'buy'])
                sell_trades = len([t for t in backtest_record.trades if t['type'] == 'sell'])
                
                # 计算止盈止损统计
                exit_reasons = [t.get('reason', '') for t in backtest_record.trades if t['type'] == 'sell']
                profit_count = len([r for r in exit_reasons if r.startswith('profit_')])
                loss_count = len([r for r in exit_reasons if r.startswith('loss_')])
                holding_count = len([r for r in exit_reasons if r == 'holding_days'])
                final_count = len([r for r in exit_reasons if r == 'final_close'])
                
                # 保存回测记录
                if backtest_record.daily_records:
                    daily_df = pd.DataFrame(backtest_record.daily_records)
                    daily_df.to_csv('./stock_select/backtest_daily.csv', index=False)
                
                if backtest_record.trades:
                    trade_df = pd.DataFrame(backtest_record.trades)
                    trade_df.to_csv('./stock_select/backtest_trades.csv', index=False)
                
                if backtest_record.equity_curve:
                    equity_df = pd.DataFrame(backtest_record.equity_curve)
                    equity_df.to_csv('./stock_select/backtest_equity.csv', index=False)
                
                result = {
                    'status': 'success',
                    'initial_capital': backtest_record.initial_capital,
                    'final_capital': backtest_record.capital,
                    'total_return': total_return,
                    'avg_return': avg_return,
                    'win_rate': win_rate,
                    'max_return': max_return,
                    'min_return': min_return,
                    'max_drawdown': max_drawdown,
                    'sharpe_ratio': sharpe_ratio,
                    'total_trades': buy_trades,
                    'buy_trades': buy_trades,
                    'sell_trades': sell_trades,
                    'profit_trades': profit_count,
                    'loss_trades': loss_count,
                    'holding_trades': holding_count,
                    'final_trades': final_count,
                    'daily_records': './stock_select/backtest_daily.csv',
                    'trade_records': './stock_select/backtest_trades.csv',
                    'equity_curve': './stock_select/backtest_equity.csv'
                }
                
                return result
        
        return {'status': 'no_trades'}



def create_stop_config(profit_type=None, profit_value=None, 
                      loss_type=None, loss_value=None, 
                      time_stop=None):
    """
    创建止盈止损配置
    
    Args:
        profit_type: 止盈类型
        profit_value: 止盈值
        loss_type: 止损类型
        loss_value: 止损值
        time_stop: 时间止损天数
        
    Returns:
        StopConfig: 止盈止损配置对象
    """
    return StopConfig(
        profit_type=profit_type,
        profit_value=profit_value,
        loss_type=loss_type,
        loss_value=loss_value,
        time_stop=time_stop
    )


class Position:
    """
    持仓记录类
    """
    
    def __init__(self, ts_code, entry_date, entry_price, quantity, stop_config=None):
        """
        初始化持仓记录
        
        Args:
            ts_code: 股票代码
            entry_date: 入场日期
            entry_price: 入场价格
            quantity: 持仓数量
            stop_config: 止盈止损配置
        """
        self.ts_code = ts_code
        self.entry_date = entry_date
        self.entry_price = entry_price
        self.quantity = quantity
        self.stop_config = stop_config
        self.current_price = entry_price
        self.highest_price = entry_price
        self.hold_days = 0
        self.exit_date = None
        self.exit_price = None
        self.exit_reason = None
        self.returns = None


class BacktestRecord:
    """
    回测记录类
    """
    
    def __init__(self, initial_capital):
        """
        初始化回测记录
        
        Args:
            initial_capital: 初始资金
        """
        self.initial_capital = initial_capital
        self.capital = initial_capital
        self.positions = {}
        self.trades = []
        self.daily_records = []
        self.equity_curve = []

    def add_position(self, position):
        """
        添加持仓
        
        Args:
            position: 持仓对象
        """
        self.positions[position.ts_code] = position

    def remove_position(self, ts_code):
        """
        移除持仓
        
        Args:
            ts_code: 股票代码
        """
        if ts_code in self.positions:
            del self.positions[ts_code]

    def add_trade(self, trade):
        """
        添加交易记录
        
        Args:
            trade: 交易记录
        """
        self.trades.append(trade)

    def add_daily_record(self, date, capital, total_asset, equity):
        """
        添加每日记录
        
        Args:
            date: 日期
            capital: 资金余额
            total_asset: 总资产
            equity: 净值
        """
        self.daily_records.append({
            'date': date,
            'capital': capital,
            'total_asset': total_asset,
            'equity': equity
        })

    def add_equity_point(self, date, equity):
        """
        添加净值点
        
        Args:
            date: 日期
            equity: 净值
        """
        self.equity_curve.append({
            'date': date,
            'equity': equity
        })

    def get_total_asset(self, price_data):
        """
        计算总资产
        
        Args:
            price_data: 价格数据
            
        Returns:
            float: 总资产
        """
        asset = self.capital
        for ts_code, position in self.positions.items():
            if ts_code in price_data:
                asset += position.quantity * price_data[ts_code]
        return asset

    def get_equity(self, price_data):
        """
        计算净值
        
        Args:
            price_data: 价格数据
            
        Returns:
            float: 净值
        """
        total_asset = self.get_total_asset(price_data)
        return total_asset / self.initial_capital


def main(backtest=False):
    """主函数"""
    # 初始化选股器
    selector = StockSelector(
        date_start='2026-01-01',
        date_end='2026-03-23',
        data_savedir='./stock_select/data/'
    )
    
    # 选股
    print("开始选股...")
    selected_stocks = selector.select_stocks(max_stocks=20, backtest=backtest)
    
    if not selected_stocks.empty:

        # 保存结果
        selected_stocks.to_csv('./stock_select/selected_stocks.csv', index=False)
        print("\n选股结果已保存至: ./stock_select/selected_stocks.csv")
        
        # 回测
        print("\n开始回测...")
        stop_config = create_stop_config(
            profit_type='percentage', profit_value=0.20,  # 20%止盈
            loss_type='percentage', loss_value=0.05,  # 5%止损
            time_stop=14  # 14天时间止损
        )
        backtest_result = selector.backtest_strategy(selected_stocks, holding_days=14, stop_config=stop_config)
        print("回测结果:")
        for key, value in backtest_result.items():
            if isinstance(value, float):
                print(f"{key}: {value:.4f}")
            else:
                print(f"{key}: {value}")
    else:
        print("未选出符合条件的股票")


if __name__ == '__main__':
    main(backtest=False)

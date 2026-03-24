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
            df = self.pro.index_weight(index_code='399300.SZ', start_date=self.date_start, end_date=self.date_end)
            return [code + ('.SH' if code.startswith('6') else '.SZ') for code in df['con_code'].tolist()]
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
    
    
    
    
    
    def backtest_strategy(self, selected_stocks, initial_capital=1000000, holding_days=20, stop_config=None):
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
        
        total_returns = []
        capital = initial_capital
        trade_records = []
        
        # 检查是否是回测模式的结果（包含trade_date列）
        if 'trade_date' in selected_stocks.columns:
            # 按日期分组回测
            grouped = selected_stocks.groupby('trade_date')
            
            for trade_date, group in grouped:
                # 计算每只股票的资金分配
                stock_count = len(group)
                if stock_count > 0:
                    capital_per_stock = initial_capital / stock_count
                    
                    for _, stock in group.iterrows():
                        ts_code = stock['ts_code']
                        entry_date = pd.to_datetime(trade_date)
                        
                        try:
                            daily_df = self.get_daily_data(ts_code)
                            if daily_df is None or daily_df.empty:
                                continue
                            
                            # 找到入场日期
                            mask = daily_df['trade_date'] == entry_date
                            if mask.any():
                                # 使用位置索引而不是标签索引
                                entry_pos = mask.idxmax()  # 获取第一个匹配项的位置
                                entry_idx = daily_df.index.get_loc(entry_pos)  # 转换为位置索引
                                entry_price = daily_df.iloc[entry_idx]['close']
                                highest_price = entry_price
                                exit_idx = entry_idx + holding_days
                                exit_price = None
                                exit_date = None
                                exit_reason = 'holding_days'
                                
                                # 检查止盈止损
                                if stop_config:
                                    # 逐日检查止盈止损条件
                                    for day in range(1, holding_days + 1):
                                        current_idx = entry_idx + day
                                        if current_idx >= len(daily_df):
                                            break
                                        # print(current_idx)
                                        # print(daily_df.iloc[current_idx])
                                        current_price = daily_df.iloc[current_idx]['close']
                                        highest_price = max(highest_price, current_price)
                                        
                                        # 检查止盈条件
                                        profit_trigger, profit_type = stop_config.check_profit_condition(
                                            current_price, entry_price, highest_price
                                        )
                                        if profit_trigger:
                                            exit_idx = current_idx
                                            exit_price = current_price
                                            exit_date = daily_df.iloc[exit_idx]['trade_date']
                                            exit_reason = f'profit_{profit_type}'
                                            break
                                        
                                        # 检查止损条件
                                        loss_trigger, loss_type = stop_config.check_loss_condition(
                                            current_price, entry_price, day
                                        )
                                        if loss_trigger:
                                            exit_idx = current_idx
                                            exit_price = current_price
                                            exit_date = daily_df.iloc[exit_idx]['trade_date']
                                            exit_reason = f'loss_{loss_type}'
                                            break
                                
                                # 如果没有触发止盈止损，使用默认持有天数
                                if exit_price is None and exit_idx < len(daily_df):
                                    exit_price = daily_df.iloc[exit_idx]['close']
                                    exit_date = daily_df.iloc[exit_idx]['trade_date']
                                
                                if exit_price is not None:
                                    returns = (exit_price - entry_price) / entry_price
                                    total_returns.append(returns)
                                    # print(daily_df.iloc[entry_idx:exit_idx+1])
                                    # print(f"{ts_code} {entry_date} {exit_date} {exit_reason} {returns:.2%}")
                      
                                    
                                    # 记录交易
                                    trade_records.append({
                                        'ts_code': ts_code,
                                        'entry_date': entry_date.strftime('%Y-%m-%d'),
                                        'exit_date': exit_date.strftime('%Y-%m-%d') if exit_date else None,
                                        'entry_price': entry_price,
                                        'exit_price': exit_price,
                                        'returns': returns,
                                        'exit_reason': exit_reason
                                    })
                        except Exception as e:
                            print(f"回测{ts_code}时出错: {e}")
                            continue
        else:
            # 非回测模式，使用latest_date
            for _, stock in selected_stocks.iterrows():
                ts_code = stock['ts_code']
                entry_date = pd.to_datetime(stock['latest_date'])
                
                try:
                    daily_df = self.get_daily_data(ts_code)
                    if daily_df is None or daily_df.empty:
                        continue
                    
                    # 找到入场日期
                    mask = daily_df['trade_date'] == entry_date
                    if mask.any():
                        # 使用位置索引而不是标签索引
                        entry_pos = mask.idxmax()  # 获取第一个匹配项的位置
                        entry_idx = daily_df.index.get_loc(entry_pos)  # 转换为位置索引
                        entry_price = daily_df.iloc[entry_idx]['close']
                        highest_price = entry_price
                        exit_idx = entry_idx + holding_days
                        exit_price = None
                        exit_date = None
                        exit_reason = 'holding_days'
                        
                        # 检查止盈止损
                        if stop_config:
                            # 逐日检查止盈止损条件
                            for day in range(1, holding_days + 1):
                                current_idx = entry_idx + day
                                if current_idx >= len(daily_df):
                                    break
                                
                                current_price = daily_df.iloc[current_idx]['close']
                                highest_price = max(highest_price, current_price)
                                
                                # 检查止盈条件
                                profit_trigger, profit_type = stop_config.check_profit_condition(
                                    current_price, entry_price, highest_price
                                )
                                if profit_trigger:
                                    exit_idx = current_idx
                                    exit_price = current_price
                                    exit_date = daily_df.iloc[exit_idx]['trade_date']
                                    exit_reason = f'profit_{profit_type}'
                                    break
                                
                                # 检查止损条件
                                loss_trigger, loss_type = stop_config.check_loss_condition(
                                    current_price, entry_price, day
                                )
                                if loss_trigger:
                                    exit_idx = current_idx
                                    exit_price = current_price
                                    exit_date = daily_df.iloc[exit_idx]['trade_date']
                                    exit_reason = f'loss_{loss_type}'
                                    break
                        
                        # 如果没有触发止盈止损，使用默认持有天数
                        if exit_price is None and exit_idx < len(daily_df):
                            exit_price = daily_df.iloc[exit_idx]['close']
                            exit_date = daily_df.iloc[exit_idx]['trade_date']
                        
                        if exit_price is not None:
                            returns = (exit_price - entry_price) / entry_price
                            total_returns.append(returns)
                            
                            # 记录交易
                            trade_records.append({
                                'ts_code': ts_code,
                                'entry_date': entry_date.strftime('%Y-%m-%d'),
                                'exit_date': exit_date.strftime('%Y-%m-%d') if exit_date else None,
                                'entry_price': entry_price,
                                'exit_price': exit_price,
                                'returns': returns,
                                'exit_reason': exit_reason
                            })
                except Exception as e:
                    print(f"回测{ts_code}时出错: {e}")
                    continue
        
        if total_returns:
            avg_return = np.mean(total_returns)
            win_rate = len([r for r in total_returns if r > 0]) / len(total_returns)
            max_return = max(total_returns)
            min_return = min(total_returns)
            total_return = (1 + avg_return) ** (252 / holding_days) - 1  # 年化收益率
            
            # 计算夏普比率（假设无风险利率为3%）
            risk_free_rate = 0.03
            if len(total_returns) > 1:
                sharpe_ratio = (np.mean(total_returns) - risk_free_rate/252*holding_days) / np.std(total_returns)
            else:
                sharpe_ratio = 0
            
            # 计算止盈止损统计
            exit_reasons = [record['exit_reason'] for record in trade_records if 'exit_reason' in record]
            profit_count = len([r for r in exit_reasons if r.startswith('profit_')])
            loss_count = len([r for r in exit_reasons if r.startswith('loss_')])
            holding_count = len([r for r in exit_reasons if r == 'holding_days'])
            
            result = {
                'status': 'success',
                'avg_return': avg_return,
                'total_return': total_return,
                'win_rate': win_rate,
                'max_return': max_return,
                'min_return': min_return,
                'total_trades': len(total_returns),
                'sharpe_ratio': sharpe_ratio,
                'final_capital': initial_capital * (1 + avg_return),
                'profit_trades': profit_count,
                'loss_trades': loss_count,
                'holding_trades': holding_count
            }
            
            # 保存交易记录
            if trade_records:
                trade_df = pd.DataFrame(trade_records)
                trade_df.to_csv('./stock_select/backtest_trades.csv', index=False)
                result['trade_records'] = './stock_select/backtest_trades.csv'
            
            return result
        else:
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


def main(backtest=False):
    """主函数"""
    # 初始化选股器
    selector = StockSelector(
        date_start='2022-01-01',
        date_end='2023-01-01',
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
            profit_type='percentage', profit_value=0.15,  # 15%止盈
            loss_type='percentage', loss_value=0.05,  # 10%止损
            time_stop=10  # 20天时间止损
        )
        backtest_result = selector.backtest_strategy(selected_stocks, holding_days=10, stop_config=stop_config)
        print("回测结果:")
        for key, value in backtest_result.items():
            if isinstance(value, float):
                print(f"{key}: {value:.4f}")
            else:
                print(f"{key}: {value}")
    else:
        print("未选出符合条件的股票")


if __name__ == '__main__':
    main(backtest=True)

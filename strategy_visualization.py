import mplfinance as mpf
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch


class StrategyVisualizer:
    """策略买卖点可视化类"""
    
    def __init__(self, style='binance'):
        """
        初始化可视化器
        
        Args:
            style: mplfinance样式，可选 'binance', 'yahoo', 'charles', 'mike' 等
        """
        self.style = style
        self.mpf_style = self._create_style()
        
    def _create_style(self):
        """创建自定义样式"""
        # 中国市场：红色涨，绿色跌
        mc = mpf.make_marketcolors(
            up='red',
            down='green',
            edge='inherit',
            wick='inherit',
            volume='in'
        )
        
        style = mpf.make_mpf_style(
            marketcolors=mc,
            gridstyle='-',
            gridcolor='lightgray',
            figcolor='white',
            facecolor='white'
        )
        return style
    
    def prepare_data(self, df):
        """
        准备数据格式
        
        Args:
            df: DataFrame，包含以下列：
                - trade_date: 交易日期
                - open: 开盘价
                - high: 最高价
                - low: 最低价
                - close: 收盘价
                - volume: 成交量（可选）
                - 各种信号列（如 rsrs_flag, rsrs_std_flag 等）
        
        Returns:
            处理后的DataFrame，索引为日期
        """
        data = df.copy()
        
        # 确保日期格式正确
        if 'trade_date' in data.columns:
            data['trade_date'] = pd.to_datetime(data['trade_date'])
            data.set_index('trade_date', inplace=True)
        
        # 确保列名符合mplfinance要求
        column_mapping = {
            'open': 'open',
            'high': 'high',
            'low': 'low',
            'close': 'close',
            'volume': 'volume'
        }
        
        for old_name, new_name in column_mapping.items():
            if old_name in data.columns:
                data.rename(columns={old_name: new_name}, inplace=True)
        
        # 按日期排序
        data.sort_index(inplace=True)
        
        return data
    
    def extract_signals(self, df, buy_col, sell_col=None):
        """
        提取买卖信号点
        
        Args:
            df: DataFrame
            buy_col: 买入信号列名（值为1表示买入）
            sell_col: 卖出信号列名（值为-1表示卖出），如果为None则使用buy_col
        
        Returns:
            buy_signals: 买入信号DataFrame（包含Open, High, Low, Close）
            sell_signals: 卖出信号DataFrame
        """
        if sell_col is None:
            sell_col = buy_col
            
        buy_signals = df[df[buy_col] == 1].copy()
        sell_signals = df[df[sell_col] == -1].copy()
        
        return buy_signals, sell_signals
    
    def _calculate_figsize(self, data_count, base_width=14, base_height=10, 
                           max_width=30, max_height=20, width_per_100=1.5, height_per_100=1.0):
        """
        根据数据量计算合适的画布大小
        
        Args:
            data_count: 数据点数量
            base_width: 基础宽度
            base_height: 基础高度
            max_width: 最大宽度
            max_height: 最大高度
            width_per_100: 每100个数据点增加的宽度
            height_per_100: 每100个数据点增加的高度
        
        Returns:
            (width, height): 画布尺寸
        """
        # 计算每100个数据点的增量
        hundreds = data_count / 100.0
        
        # 计算宽度和高度
        width = base_width + (hundreds * width_per_100)
        height = base_height + (hundreds * height_per_100)
        
        # 限制最大值
        width = min(width, max_width)
        height = min(height, max_height)
        
        # 确保最小值
        width = max(width, base_width)
        height = max(height, base_height)
        
        return (width, height)
    
    def plot_with_signals(self, df, buy_col='rsrs_flag', sell_col=None, 
                         title=None, save_path=None, figsize=None,
                         addplot_list=None, panel_ratios=(3, 1),
                         auto_figsize=True, max_days=600):
        """
        绘制K线图和买卖点
        
        Args:
            df: DataFrame，包含OHLC数据和信号列
            buy_col: 买入信号列名
            sell_col: 卖出信号列名，默认为buy_col
            title: 图表标题
            save_path: 保存路径，如果为None则显示图表
            figsize: 图表大小，如果为None且auto_figsize为True，则自动计算
            addplot_list: 额外的绘图列表（如均线等）
            panel_ratios: 主图和副图的比例
            auto_figsize: 是否根据数据量自动调整画布大小
            max_days: 最大显示天数，超过则使用最新的N天数据
        """
        # 准备数据
        data = self.prepare_data(df)
        
        # 限制数据量，只使用最新的max_days天数据
        if len(data) > max_days:
            data = data.tail(max_days)
            if title:
                title += f' (最近{max_days}天)'
            else:
                ts_code = data['ts_code'].iloc[0] if 'ts_code' in data.columns else ''
                title = f'{ts_code} Strategy Signals (最近{max_days}天)'
        
        # 自动计算画布大小
        if auto_figsize and figsize is None:
            figsize = self._calculate_figsize(len(data))
        
        # 提取买卖信号
        buy_signals, sell_signals = self.extract_signals(data, buy_col, sell_col)
        
        # 创建额外的绘图列表
        apds = []
        
        # 添加买入信号（向上三角形，红色）
        if not buy_signals.empty:
            buy_scatter = mpf.make_addplot(
                [data['low'].loc[idx] * 0.98 if idx in buy_signals.index else np.nan 
                 for idx in data.index],
                type='scatter',
                markersize=100,
                marker='^',
                color='red',
                label='Buy Signal'
            )
            apds.append(buy_scatter)
        
        # 添加卖出信号（向下三角形，绿色）
        if not sell_signals.empty:
            sell_scatter = mpf.make_addplot(
                [data['High'].loc[idx] * 1.02 if idx in sell_signals.index else np.nan 
                 for idx in data.index],
                type='scatter',
                markersize=100,
                marker='v',
                color='green',
                label='Sell Signal'
            )
            apds.append(sell_scatter)
        
        # 添加用户自定义的额外绘图
        if addplot_list:
            apds.extend(addplot_list)
        
        # 设置标题
        if title is None:
            ts_code = data['ts_code'].iloc[0] if 'ts_code' in data.columns else ''
            title = f'{ts_code} Strategy Signals'
        
        # 绘制图表
        fig, axes = mpf.plot(
            data,
            type='candle',
            style=self.mpf_style,
            title=title,
            ylabel='Price',
            volume=True,
            ylabel_lower='volume',
            addplot=apds if apds else None,
            figsize=figsize,
            returnfig=True,
            panel_ratios=panel_ratios
        )
        
        # 添加图例
        if not buy_signals.empty or not sell_signals.empty:
            axes[0].legend(loc='upper left')
        
        # 保存或显示
        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            print(f"图表已保存至: {save_path}")
        else:
            plt.show()
        
        plt.close()
        
        return fig, axes
    
    def plot_multiple_strategies(self, df, signal_configs, 
                                  title=None, save_path=None, figsize=None,
                                  auto_figsize=True, max_days=600):
        """
        绘制多个策略的买卖点对比图
        
        Args:
            df: DataFrame，包含OHLC数据和多个信号列
            signal_configs: 信号配置列表，每个元素为字典：
                - name: 策略名称
                - buy_col: 买入信号列名
                - sell_col: 卖出信号列名（可选）
                - color: 标记颜色（可选）
            title: 图表标题
            save_path: 保存路径
            figsize: 图表大小，如果为None且auto_figsize为True，则自动计算
            auto_figsize: 是否根据数据量自动调整画布大小
            max_days: 最大显示天数，超过则使用最新的N天数据
        """
        data = self.prepare_data(df)
        
        # 限制数据量，只使用最新的max_days天数据
        if len(data) > max_days:
            data = data.tail(max_days)
            if title:
                title += f' (最近{max_days}天)'
            else:
                ts_code = data['ts_code'].iloc[0] if 'ts_code' in data.columns else ''
                title = f'{ts_code} Multiple Strategies Comparison (最近{max_days}天)'
        
        # 自动计算画布大小
        if auto_figsize and figsize is None:
            figsize = self._calculate_figsize(len(data))
        
        apds = []
        colors = ['red', 'blue', 'purple', 'orange', 'cyan']
        
        for i, config in enumerate(signal_configs):
            name = config['name']
            buy_col = config['buy_col']
            sell_col = config.get('sell_col', buy_col)
            color = config.get('color', colors[i % len(colors)])
            
            buy_signals, sell_signals = self.extract_signals(data, buy_col, sell_col)
            
            # 买入信号
            if not buy_signals.empty:
                buy_marker = mpf.make_addplot(
                    [data['low'].loc[idx] * 0.98 if idx in buy_signals.index else np.nan 
                     for idx in data.index],
                    type='scatter',
                    markersize=80,
                    marker='^',
                    color=color,
                    label=f'{name} Buy'
                )
                apds.append(buy_marker)
            
            # 卖出信号
            if not sell_signals.empty:
                sell_marker = mpf.make_addplot(
                    [data['High'].loc[idx] * 1.02 if idx in sell_signals.index else np.nan 
                     for idx in data.index],
                    type='scatter',
                    markersize=80,
                    marker='v',
                    color=color,
                    label=f'{name} Sell'
                )
                apds.append(sell_marker)
        
        if title is None:
            ts_code = data['ts_code'].iloc[0] if 'ts_code' in data.columns else ''
            title = f'{ts_code} Multiple Strategies Comparison'
        
        fig, axes = mpf.plot(
            data,
            type='candle',
            style=self.mpf_style,
            title=title,
            ylabel='Price',
            volume=True,
            ylabel_lower='volume',
            addplot=apds if apds else None,
            figsize=figsize,
            returnfig=True
        )
        
        if apds:
            axes[0].legend(loc='upper left', ncol=2)
        
        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            print(f"图表已保存至: {save_path}")
        else:
            plt.show()
        
        plt.close()
        
        return fig, axes


def plot_trade_history(trade_history_df, stock_data_dict, save_dir='./charts/', max_days=600):
    """
    根据交易历史绘制买卖点图表
    
    Args:
        trade_history_df: 交易历史DataFrame
        stock_data_dict: 股票数据字典 {ts_code: DataFrame}
        save_dir: 图表保存目录
        max_days: 最大显示天数，超过则使用最新的N天数据
    """
    import os
    os.makedirs(save_dir, exist_ok=True)
    
    visualizer = StrategyVisualizer()
    
    # 按股票分组
    for ts_code in trade_history_df['ts_code'].unique():
        if ts_code not in stock_data_dict:
            continue
            
        stock_trades = trade_history_df[trade_history_df['ts_code'] == ts_code]
        stock_data = stock_data_dict[ts_code].copy()
        
        # 在股票数据中添加交易标记
        stock_data['trade_flag'] = 0
        for _, trade in stock_trades.iterrows():
            trade_date = pd.to_datetime(trade['trade_date'])
            if trade_date in stock_data.index:
                if trade['trade_type'] == 'B':
                    stock_data.loc[trade_date, 'trade_flag'] = 1
                elif trade['trade_type'] == 'S':
                    stock_data.loc[trade_date, 'trade_flag'] = -1
        
        # 绘制图表（自动调整画布大小并限制数据量）
        save_path = os.path.join(save_dir, f'{ts_code}_trades.png')
        visualizer.plot_with_signals(
            stock_data,
            buy_col='trade_flag',
            sell_col='trade_flag',
            title=f'{ts_code} Trade History',
            save_path=save_path,
            auto_figsize=True,
            max_days=max_days
        )


if __name__ == '__main__':
    # 测试示例
    import pandas as pd
    
    # 生成示例数据
    dates = pd.date_range('2023-01-01', periods=100, freq='D')
    np.random.seed(42)
    
    data = pd.DataFrame({
        'trade_date': dates,
        'open': 100 + np.cumsum(np.random.randn(100) * 0.5),
        'high': 100 + np.cumsum(np.random.randn(100) * 0.5) + np.abs(np.random.randn(100) * 2),
        'low': 100 + np.cumsum(np.random.randn(100) * 0.5) - np.abs(np.random.randn(100) * 2),
        'close': 100 + np.cumsum(np.random.randn(100) * 0.5),
        'volume': np.random.randint(1000000, 5000000, 100),
        'ts_code': '000001.SZ'
    })
    
    # 确保价格关系正确
    data['high'] = data[['open', 'high', 'close']].max(axis=1) + np.abs(np.random.randn(100))
    data['low'] = data[['open', 'low', 'close']].min(axis=1) - np.abs(np.random.randn(100))
    
    # 添加模拟信号
    data['rsrs_flag'] = 0
    data.loc[10, 'rsrs_flag'] = 1
    data.loc[30, 'rsrs_flag'] = -1
    data.loc[50, 'rsrs_flag'] = 1
    data.loc[70, 'rsrs_flag'] = -1
    data.loc[90, 'rsrs_flag'] = 1
    
    # 创建可视化器并绘图
    viz = StrategyVisualizer()
    viz.plot_with_signals(data, buy_col='rsrs_flag', title='Test Strategy Signals')

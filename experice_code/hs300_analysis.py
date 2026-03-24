import akshare as ak
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np

# 添加中文字体支持
plt.rcParams['font.sans-serif'] = ['SimHei']  # 设置默认字体为黑体
plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题

# 4. 量价策略回测（扩展）
def backtest_strategy(df):
    # 当5日线上穿20日线且成交量放大时买入
    df['signal'] = (df['5d_ma'] > df['20d_ma']) & (df['volume'] > df['volume'].shift(5).mean())
    df['returns'] = df['close'].pct_change()
    strategy_returns = df['returns'] * df['signal'].shift(1)
    return (strategy_returns + 1).cumprod()

# 5. 行业板块量价对比（需额外获取板块数据）
def sector_comparison():
    sector_data = ak.stock_board_industry_index_ths()
    # 计算各板块量价变化率
    return sector_data.groupby('板块名称').apply(lambda x: x['成交量'].pct_change())

# 1. 数据获取（使用AKShare获取沪深300全量数据）
def fetch_hs300_data():
    # 获取指数行情（包含量价数据）
    df = ak.stock_zh_index_daily(symbol="sh000300")
    df['date'] = pd.to_datetime(df['date'])
    df = df.sort_values('date').set_index('date')
    return df

# 2. 核心指标计算
def calculate_technical_indicators(df):
    # 计算短期量价指标
    df['5d_ma'] = df['close'].rolling(5).mean()
    df['20d_ma'] = df['close'].rolling(20).mean()
    
    # 计算OBV能量潮指标
    df['daily_ret'] = df['close'].pct_change()
    df['obv'] = (np.sign(df['daily_ret']) * df['volume']).cumsum()
    
    # 计算量价背离信号
    df['price_high'] = df['close'].rolling(20).max()
    df['volume_low'] = df['volume'].rolling(20).min()
    df['divergence_down'] = (df['close'] == df['price_high']) & (df['volume'] == df['volume_low'])

    # 计算量价背离信号
    df['price_low'] = df['close'].rolling(20).min()
    df['volume_high'] = df['volume'].rolling(20).max()
    df['divergence_up'] = (df['close'] == df['price_low']) & (df['volume'] == df['volume_high'])



    # 新增MFI指标计算
    # 计算典型价格
    typical_price = (df['high'] + df['low'] + df['close']) / 3
    
    # 计算原始资金流
    raw_money_flow = typical_price * df['volume']
    print(raw_money_flow.head(5))
    
    # 判断资金流方向
    money_flow_positive = raw_money_flow.where(typical_price > typical_price.shift(1), 0)
    money_flow_negative = raw_money_flow.where(typical_price < typical_price.shift(1), 0)
    
    print(money_flow_positive.head(5))
    # 计算14日累积资金流
    mf_ratio = (money_flow_positive.rolling(14).sum() / 
               money_flow_negative.rolling(14).sum())
    
    # 计算MFI
    df['mfi'] = 100 - (100 / (1 + mf_ratio))
    
    return df



# 3. 可视化分析
def visualize_analysis(df):
    plt.figure(figsize=(8, 6))
    
    # 价格-成交量双轴图
    ax1 = plt.subplot(3, 1, 1)
    ax1.plot(df.index, df['close'], label='收盘价')
    ax1.plot(df.index, df['5d_ma'], label='5日均线')
    ax1.plot(df.index, df['20d_ma'], label='20日均线')
    ax2 = ax1.twinx()
    ax2.bar(df.index, df['volume'], alpha=0.3, color='gray', label='成交量')
    ax1.legend(loc='upper left')
    ax2.legend(loc='upper right')
    
    # OBV能量潮分析
    plt.subplot(3, 1, 2)
    plt.plot(df.index, df['obv'], color='purple', label='OBV能量潮')
    plt.scatter(df[df['divergence_down']].index, 
                df[df['divergence_down']]['obv'], 
                color='green', marker='^', label='量价底背离')
    
    plt.scatter(df[df['divergence_up']].index, 
                df[df['divergence_up']]['obv'], 
                color='red', marker='^', label='量价顶背离')
    plt.legend()
    
    # 量价相关系数热力图
    # plt.subplot(3, 1, 3)
    # corr_matrix = df[['close', 'volume', 'obv']].corr()
    # sns.heatmap(corr_matrix, annot=True, cmap='coolwarm')

    # 新增MFI分析
    plt.subplot(3, 1, 3)  # 原热力图改为第四个subplot
    plt.plot(df.index, df['mfi'], label='MFI')
    plt.axhline(80, color='red', linestyle='--')
    plt.axhline(20, color='green', linestyle='--')
    plt.title('资金流量指数(MFI)')
    plt.legend()
    
    plt.tight_layout()
    plt.show()

# 主程序
if __name__ == "__main__":
    hs300 = fetch_hs300_data()
    hs300 = calculate_technical_indicators(hs300)
    visualize_analysis(hs300[-450:-180])  # 分析最近120个交易日
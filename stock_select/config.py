# 选股配置

# 数据配置
DATE_START = '2023-01-01'
DATE_END = '2024-01-01'
DATA_SAVEDIR = './stock_select/data/'

# 选股配置
MAX_STOCKS = 20  # 最大选股数量
HOLDING_DAYS = 20  # 回测持有天数
INITIAL_CAPITAL = 1000000  # 回测初始资金

# 技术指标配置
MA_WINDOWS = [10, 20, 50]  # 均线窗口
MACD_FAST = 12  # MACD快线
MACD_SLOW = 26  # MACD慢线
MACD_SIGNAL = 9  # MACD信号
RSI_WINDOW = 14  # RSI窗口
KDJ_WINDOW = 9  # KDJ窗口

# 趋势判断配置
WEEKLY_TREND_THRESHOLDS = {
    'strong_bull': 40,
    'bull': 10,
    'neutral': -10,
    'bear': -40
}

# 入场时机配置
DAILY_ENTRY_THRESHOLD = 50  # 日线入场得分阈值

# 股票代码列表（可从外部文件加载）
DEFAULT_STOCK_CODES = [
    "600036.SH", "600519.SH", "601318.SH", "601398.SH", "601888.SH",
    "000001.SZ", "000333.SZ", "000858.SZ", "002594.SZ", "300750.SZ",
    "600028.SH", "600031.SH", "600048.SH", "600104.SH", "600196.SH",
    "600276.SH", "600585.SH", "600703.SH", "600837.SH", "601111.SH",
    "601166.SH", "601186.SH", "601211.SH", "601288.SH", "601328.SH",
    "601336.SH", "601601.SH", "601628.SH", "601668.SH", "601688.SH"
]

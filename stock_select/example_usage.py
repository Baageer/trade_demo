"""
选股系统使用示例
"""

from stock_selector import StockSelector
from config import DATE_START, DATE_END, DATA_SAVEDIR, MAX_STOCKS


def example_basic_usage():
    """基本使用示例"""
    print("=== 基本选股示例 ===")
    
    # 初始化选股器
    selector = StockSelector(
        date_start=DATE_START,
        date_end=DATE_END,
        data_savedir=DATA_SAVEDIR
    )
    
    # 执行选股
    selected_stocks = selector.select_stocks(max_stocks=MAX_STOCKS)
    
    if not selected_stocks.empty:
        print("\n选股结果:")
        print(selected_stocks[['ts_code', 'weekly_trend', 'total_score', 'signal', 'latest_price']])
        
        # 保存结果
        selected_stocks.to_csv('./stock_select/selected_stocks.csv', index=False)
        print("\n结果已保存至: ./stock_select/selected_stocks.csv")
    else:
        print("未选出符合条件的股票")


def example_custom_stocks():
    """自定义股票列表示例"""
    print("\n=== 自定义股票列表示例 ===")
    
    # 自定义股票列表
    custom_stocks = [
        "600036.SH", "600519.SH", "000333.SZ", "000858.SZ", "601318.SH"
    ]
    
    # 初始化选股器
    selector = StockSelector(
        code_list=custom_stocks,
        date_start=DATE_START,
        date_end=DATE_END,
        data_savedir=DATA_SAVEDIR
    )
    
    # 执行选股
    selected_stocks = selector.select_stocks(max_stocks=10)
    
    if not selected_stocks.empty:
        print("\n选股结果:")
        print(selected_stocks[['ts_code', 'weekly_trend', 'total_score', 'signal']])
    else:
        print("未选出符合条件的股票")


def example_backtest():
    """回测示例"""
    print("\n=== 回测示例 ===")
    
    # 初始化选股器
    selector = StockSelector(
        date_start=DATE_START,
        date_end=DATE_END,
        data_savedir=DATA_SAVEDIR
    )
    
    # 选股
    selected_stocks = selector.select_stocks(max_stocks=10)
    
    if not selected_stocks.empty:
        # 执行回测
        backtest_result = selector.backtest_strategy(
            selected_stocks,
            initial_capital=1000000,
            holding_days=20
        )
        
        print("\n回测结果:")
        for key, value in backtest_result.items():
            if isinstance(value, float):
                print(f"{key}: {value:.4f}")
            else:
                print(f"{key}: {value}")
    else:
        print("未选出符合条件的股票，无法回测")


def example_indicator_calculation():
    """指标计算示例"""
    print("\n=== 指标计算示例 ===")
    
    # 初始化选股器
    selector = StockSelector(
        date_start=DATE_START,
        date_end=DATE_END,
        data_savedir=DATA_SAVEDIR
    )
    
    # 获取单只股票数据
    ts_code = "600519.SH"  # 贵州茅台
    
    # 获取日线数据并计算指标
    daily_df = selector.get_daily_data(ts_code)
    daily_df = selector.calculate_indicators(daily_df, freq='daily')
    
    if daily_df is not None and not daily_df.empty:
        print(f"\n{ts_code} 日线指标:")
        print(daily_df[['trade_date', 'close', 'MA10', 'MA20', 'MACD', 'RSI', 'K', 'D', 'J']].tail(10))
    
    # 获取周线数据并计算指标
    weekly_df = selector.get_weekly_data(ts_code)
    weekly_df = selector.calculate_indicators(weekly_df, freq='weekly')
    
    if weekly_df is not None and not weekly_df.empty:
        print(f"\n{ts_code} 周线指标:")
        print(weekly_df[['trade_date', 'close', 'MA10', 'MA20', 'MACD', 'RSI']].tail(10))


if __name__ == '__main__':
    # 运行各个示例
    example_basic_usage()
    example_custom_stocks()
    example_backtest()
    example_indicator_calculation()

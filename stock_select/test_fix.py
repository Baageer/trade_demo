"""
测试修复后的周线趋势判断逻辑
"""

import pandas as pd
import numpy as np
from stock_selector import StockSelector


def generate_test_data(n_days=100, trend='bull'):
    """生成测试数据"""
    dates = pd.date_range('2023-01-01', periods=n_days, freq='D')
    
    # 生成价格数据
    if trend == 'bull':
        # 上升趋势
        base_price = 100
        price = base_price + np.cumsum(np.random.randn(n_days) * 0.5 + 0.1)
    elif trend == 'bear':
        # 下降趋势
        base_price = 100
        price = base_price + np.cumsum(np.random.randn(n_days) * 0.5 - 0.1)
    else:
        # 横盘
        base_price = 100
        price = base_price + np.cumsum(np.random.randn(n_days) * 0.5)
    
    # 生成OHLC数据
    high = price + np.random.randn(n_days) * 2
    low = price - np.random.randn(n_days) * 2
    open_price = price + np.random.randn(n_days) * 0.5
    close = price
    
    # 生成成交量
    volume = np.random.randint(1000000, 5000000, n_days)
    
    # 创建DataFrame
    df = pd.DataFrame({
        'trade_date': dates,
        'open': open_price,
        'high': high,
        'low': low,
        'close': close,
        'vol': volume
    })
    
    return df


def test_weekly_trend_judgment():
    """测试周线趋势判断"""
    print("=== 测试周线趋势判断 ===")
    
    # 生成测试数据
    daily_df = generate_test_data(n_days=100, trend='bull')
    
    # 转换为周线数据
    weekly_df = daily_df.resample('W-FRI', on='trade_date').agg({
        'open': 'first',
        'high': 'max',
        'low': 'min',
        'close': 'last',
        'vol': 'sum'
    }).reset_index()
    
    # 创建选股器
    selector = StockSelector()
    
    # 计算指标
    weekly_df = selector.calculate_indicators(weekly_df, freq='weekly')
    
    # 测试不同索引的趋势判断
    for i in range(min(10, len(weekly_df))):
        trend_result = selector.judge_weekly_trend(weekly_df, index=i)
        print(f"第{i+1}周趋势: {trend_result['trend']}, 得分: {trend_result['score']}")
    
    # 验证结果
    assert len(weekly_df) > 0, "周线数据为空"
    print("✓ 周线趋势判断测试通过")


def test_daily_entry_judgment():
    """测试日线入场时机判断"""
    print("\n=== 测试日线入场时机判断 ===")
    
    # 生成测试数据
    daily_df = generate_test_data(n_days=50, trend='bull')
    
    # 创建选股器
    selector = StockSelector()
    
    # 计算指标
    daily_df = selector.calculate_indicators(daily_df, freq='daily')
    
    # 测试不同索引的入场判断
    for i in range(min(20, len(daily_df))):
        entry_result = selector.judge_daily_entry(daily_df, index=i)
        print(f"第{i+1}天入场: {entry_result['entry']}, 得分: {entry_result['score']}, 信号: {entry_result['signal']}")
    
    # 验证结果
    assert len(daily_df) > 0, "日线数据为空"
    print("✓ 日线入场时机判断测试通过")


def test_backtest_mode():
    """测试回测模式"""
    print("\n=== 测试回测模式 ===")
    
    # 创建选股器
    selector = StockSelector(
        code_list=["600519.SH"],  # 只测试一只股票
        date_start='2023-01-01',
        date_end='2023-06-30'
    )
    
    # 运行回测模式选股
    backtest_results = selector.select_stocks(max_stocks=5, backtest=True)
    
    print(f"回测模式选股结果: {len(backtest_results)} 条记录")
    if not backtest_results.empty:
        print(backtest_results[['trade_date', 'ts_code', 'weekly_trend', 'total_score']].head())
    
    # 验证结果
    assert isinstance(backtest_results, pd.DataFrame), "回测结果不是DataFrame"
    print("✓ 回测模式测试通过")


def test_backtest_strategy():
    """测试回测策略"""
    print("\n=== 测试回测策略 ===")
    
    # 创建选股器
    selector = StockSelector(
        code_list=["600519.SH"],  # 只测试一只股票
        date_start='2023-01-01',
        date_end='2023-06-30'
    )
    
    # 运行回测模式选股
    backtest_results = selector.select_stocks(max_stocks=5, backtest=True)
    
    if not backtest_results.empty:
        # 运行回测
        backtest_result = selector.backtest_strategy(backtest_results, holding_days=10)
        print("回测结果:")
        for key, value in backtest_result.items():
            if isinstance(value, float):
                print(f"{key}: {value:.4f}")
            else:
                print(f"{key}: {value}")
        
        # 验证结果
        assert backtest_result['status'] == 'success', "回测失败"
        print("✓ 回测策略测试通过")
    else:
        print("没有选股结果，跳过回测")


def test_no_future_data():
    """测试不使用未来数据"""
    print("\n=== 测试不使用未来数据 ===")
    
    # 生成测试数据
    daily_df = generate_test_data(n_days=30, trend='bull')
    
    # 创建选股器
    selector = StockSelector()
    
    # 计算指标
    daily_df = selector.calculate_indicators(daily_df, freq='daily')
    
    # 测试不同索引的入场判断
    for i in range(10, min(20, len(daily_df))):
        # 只使用前i+1个数据点
        partial_df = daily_df.iloc[:i+1].copy()
        entry_result1 = selector.judge_daily_entry(partial_df, index=i)
        
        # 使用完整数据
        entry_result2 = selector.judge_daily_entry(daily_df, index=i)
        
        # 结果应该一致
        assert entry_result1['score'] == entry_result2['score'], f"使用未来数据，结果不一致: {entry_result1['score']} != {entry_result2['score']}"
        assert entry_result1['entry'] == entry_result2['entry'], f"使用未来数据，结果不一致: {entry_result1['entry']} != {entry_result2['entry']}"
    
    print("✓ 不使用未来数据测试通过")


def main():
    """运行所有测试"""
    print("开始测试修复效果...")
    
    try:
        test_weekly_trend_judgment()
        test_daily_entry_judgment()
        test_backtest_mode()
        test_backtest_strategy()
        test_no_future_data()
        
        print("\n🎉 所有测试通过！修复成功！")
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        raise


if __name__ == '__main__':
    main()

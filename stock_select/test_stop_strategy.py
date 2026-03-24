"""
测试止盈止损策略
"""

import pandas as pd
import numpy as np
from stock_selector import StockSelector, StopConfig, create_stop_config


def generate_test_data(n_days=20, trend='bull'):
    """生成测试数据"""
    dates = pd.date_range('2023-01-01', periods=n_days, freq='D')
    
    # 生成价格数据
    if trend == 'bull':
        # 上升趋势
        base_price = 100
        price = base_price + np.cumsum(np.random.randn(n_days) * 0.5 + 0.2)
    elif trend == 'bear':
        # 下降趋势
        base_price = 100
        price = base_price + np.cumsum(np.random.randn(n_days) * 0.5 - 0.2)
    else:
        # 横盘
        base_price = 100
        price = base_price + np.cumsum(np.random.randn(n_days) * 0.5)
    
    # 生成OHLC数据
    high = price + np.random.randn(n_days) * 1
    low = price - np.random.randn(n_days) * 1
    open_price = price + np.random.randn(n_days) * 0.2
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


def test_profit_strategies():
    """测试止盈策略"""
    print("=== 测试止盈策略 ===")
    
    # 创建选股器
    selector = StockSelector()
    
    # 测试百分比止盈
    print("\n测试百分比止盈:")
    stop_config = create_stop_config(profit_type='percentage', profit_value=0.1)  # 10%止盈
    
    # 测试触发情况
    profit_trigger, profit_type = selector.check_profit_condition(110, 100, 110, stop_config)
    print(f"价格从100涨到110 (10%): 触发止盈={profit_trigger}, 类型={profit_type}")
    assert profit_trigger == True, "10%止盈应该触发"
    
    # 测试未触发情况
    profit_trigger, profit_type = selector.check_profit_condition(105, 100, 105, stop_config)
    print(f"价格从100涨到105 (5%): 触发止盈={profit_trigger}, 类型={profit_type}")
    assert profit_trigger == False, "5%止盈不应该触发"
    
    # 测试价格目标止盈
    print("\n测试价格目标止盈:")
    stop_config = create_stop_config(profit_type='price', profit_value=110)  # 价格达到110止盈
    
    # 测试触发情况
    profit_trigger, profit_type = selector.check_profit_condition(110, 100, 110, stop_config)
    print(f"价格达到110: 触发止盈={profit_trigger}, 类型={profit_type}")
    assert profit_trigger == True, "价格达到110应该触发止盈"
    
    # 测试未触发情况
    profit_trigger, profit_type = selector.check_profit_condition(105, 100, 105, stop_config)
    print(f"价格为105: 触发止盈={profit_trigger}, 类型={profit_type}")
    assert profit_trigger == False, "价格105不应该触发止盈"
    
    # 测试移动止盈
    print("\n测试移动止盈:")
    stop_config = create_stop_config(profit_type='trailing', profit_value=0.05)  # 回撤5%止盈
    
    # 测试触发情况
    profit_trigger, profit_type = selector.check_profit_condition(104.5, 100, 110, stop_config)
    print(f"最高价格110，当前价格104.5 (回撤5%): 触发止盈={profit_trigger}, 类型={profit_type}")
    assert profit_trigger == True, "回撤5%应该触发移动止盈"
    
    # 测试未触发情况
    profit_trigger, profit_type = selector.check_profit_condition(107, 100, 110, stop_config)
    print(f"最高价格110，当前价格107 (回撤3%): 触发止盈={profit_trigger}, 类型={profit_type}")
    assert profit_trigger == False, "回撤3%不应该触发移动止盈"
    
    print("✓ 止盈策略测试通过")


def test_loss_strategies():
    """测试止损策略"""
    print("\n=== 测试止损策略 ===")
    
    # 创建选股器
    selector = StockSelector()
    
    # 测试百分比止损
    print("\n测试百分比止损:")
    stop_config = create_stop_config(loss_type='percentage', loss_value=0.05)  # 5%止损
    
    # 测试触发情况
    loss_trigger, loss_type = selector.check_loss_condition(95, 100, 1, stop_config)
    print(f"价格从100跌到95 (5%): 触发止损={loss_trigger}, 类型={loss_type}")
    assert loss_trigger == True, "5%止损应该触发"
    
    # 测试未触发情况
    loss_trigger, loss_type = selector.check_loss_condition(97, 100, 1, stop_config)
    print(f"价格从100跌到97 (3%): 触发止损={loss_trigger}, 类型={loss_type}")
    assert loss_trigger == False, "3%止损不应该触发"
    
    # 测试价格目标止损
    print("\n测试价格目标止损:")
    stop_config = create_stop_config(loss_type='price', loss_value=95)  # 价格跌破95止损
    
    # 测试触发情况
    loss_trigger, loss_type = selector.check_loss_condition(95, 100, 1, stop_config)
    print(f"价格跌破95: 触发止损={loss_trigger}, 类型={loss_type}")
    assert loss_trigger == True, "价格跌破95应该触发止损"
    
    # 测试未触发情况
    loss_trigger, loss_type = selector.check_loss_condition(97, 100, 1, stop_config)
    print(f"价格为97: 触发止损={loss_trigger}, 类型={loss_type}")
    assert loss_trigger == False, "价格97不应该触发止损"
    
    # 测试时间止损
    print("\n测试时间止损:")
    stop_config = create_stop_config(time_stop=5)  # 5天止损
    
    # 测试触发情况
    loss_trigger, loss_type = selector.check_loss_condition(98, 100, 5, stop_config)
    print(f"持有5天: 触发止损={loss_trigger}, 类型={loss_type}")
    assert loss_trigger == True, "持有5天应该触发时间止损"
    
    # 测试未触发情况
    loss_trigger, loss_type = selector.check_loss_condition(98, 100, 3, stop_config)
    print(f"持有3天: 触发止损={loss_trigger}, 类型={loss_type}")
    assert loss_trigger == False, "持有3天不应该触发时间止损"
    
    print("✓ 止损策略测试通过")


def test_backtest_with_stop():
    """
    测试带止盈止损的回测
    """
    print("\n=== 测试带止盈止损的回测 ===")
    
    # 创建选股器
    selector = StockSelector(
        code_list=["600519.SH"],  # 只测试一只股票
        date_start='2023-01-01',
        date_end='2023-06-30'
    )
    
    # 运行回测模式选股
    backtest_stocks = selector.select_stocks(max_stocks=5, backtest=True)
    
    if not backtest_stocks.empty:
        # 测试默认回测（无止损）
        print("\n测试默认回测（无止损）:")
        default_result = selector.backtest_strategy(backtest_stocks, holding_days=10)
        print(f"默认回测 - 平均收益: {default_result.get('avg_return', 0):.4f}")
        
        # 测试带止盈止损的回测
        print("\n测试带止盈止损的回测:")
        stop_config = create_stop_config(
            profit_type='percentage', profit_value=0.1,  # 10%止盈
            loss_type='percentage', loss_value=0.05,  # 5%止损
            time_stop=10  # 10天时间止损
        )
        
        stop_result = selector.backtest_strategy(backtest_stocks, holding_days=10, stop_config=stop_config)
        print(f"带止盈止损回测 - 平均收益: {stop_result.get('avg_return', 0):.4f}")
        print(f"止盈交易数: {stop_result.get('profit_trades', 0)}")
        print(f"止损交易数: {stop_result.get('loss_trades', 0)}")
        print(f"持有到期交易数: {stop_result.get('holding_trades', 0)}")
        
        # 验证结果
        assert 'profit_trades' in stop_result, "回测结果应该包含止盈交易数"
        assert 'loss_trades' in stop_result, "回测结果应该包含止损交易数"
        assert 'holding_trades' in stop_result, "回测结果应该包含持有到期交易数"
        
        print("✓ 带止盈止损的回测测试通过")
    else:
        print("没有选股结果，跳过回测")


def test_edge_cases():
    """测试边界情况"""
    print("\n=== 测试边界情况 ===")
    
    # 创建选股器
    selector = StockSelector()
    
    # 测试价格为0的情况
    stop_config = create_stop_config(profit_type='percentage', profit_value=0.1)
    profit_trigger, profit_type = selector.check_profit_condition(10, 0, 10, stop_config)
    print(f"入场价格为0: 触发止盈={profit_trigger}")
    assert profit_trigger == False, "入场价格为0不应该触发止盈"
    
    # 测试价格为None的情况
    profit_trigger, profit_type = selector.check_profit_condition(None, 100, 100, stop_config)
    print(f"当前价格为None: 触发止盈={profit_trigger}")
    assert profit_trigger == False, "价格为None不应该触发止盈"
    
    # 测试负数价格
    profit_trigger, profit_type = selector.check_profit_condition(-10, 100, 100, stop_config)
    print(f"当前价格为负数: 触发止盈={profit_trigger}")
    assert profit_trigger == False, "负数价格不应该触发止盈"
    
    # 测试负数止盈值
    stop_config = create_stop_config(profit_type='percentage', profit_value=-0.1)
    profit_trigger, profit_type = selector.check_profit_condition(110, 100, 110, stop_config)
    print(f"止盈值为负数: 触发止盈={profit_trigger}")
    assert profit_trigger == False, "负数止盈值不应该触发止盈"
    
    print("✓ 边界情况测试通过")


def main():
    """运行所有测试"""
    print("开始测试止盈止损策略...")
    
    try:
        test_profit_strategies()
        test_loss_strategies()
        test_backtest_with_stop()
        test_edge_cases()
        
        print("\n🎉 所有测试通过！止盈止损策略实现成功！")
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        raise


if __name__ == '__main__':
    main()

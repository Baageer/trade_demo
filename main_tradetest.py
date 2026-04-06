from strategy import rsrs
from account import account
from data_process import data_process
from tqdm import tqdm
from strategy_visualization import StrategyVisualizer, plot_trade_history


def make_tradelist(datetime, tradedata, topN, strategy_signals=None):
    """
    生成交易列表
    
    Args:
        datetime: 交易日期
        tradedata: 交易数据字典
        topN: 最大交易数量
        strategy_signals: 策略信号配置列表，每个元素为字典，包含以下字段：
            - name: 策略名称
            - buy_signal: 买入信号字段名
            - sell_signal: 卖出信号字段名
    
    Returns:
        交易列表
    """
    # 默认策略信号配置
    if strategy_signals is None:
        strategy_signals = [
            {
                'name': 'rsrs',
                'buy_signal': 'rsrs_flag',
                'sell_signal': 'rsrs_flag'
            }
        ]
    
    tradelist = []
    for tradedatakey in tradedata.keys():
        datatemp = tradedata[tradedatakey]
        datatemp = datatemp[datatemp['trade_date'] == datetime].copy()
        if (datatemp.shape[0]<1):
            continue
        
        dataindex = datatemp.index[0]
        if (datatemp.shape[0] == 1):
            # 检查所有策略的信号
            for signal_config in strategy_signals:
                buy_signal = signal_config['buy_signal']
                sell_signal = signal_config['sell_signal']
                
                # 检查买入信号
                if buy_signal in datatemp.columns:
                    buy_flag = datatemp.loc[dataindex, buy_signal]
                    if (buy_flag == 1):
                        datatemp['trade_type'] = "B"
                        tradelist.append(datatemp.loc[dataindex])
                        break  # 一旦找到买入信号，不再检查其他策略
                
                # 检查卖出信号
                if sell_signal in datatemp.columns:
                    sell_flag = datatemp.loc[dataindex, sell_signal]
                    if (sell_flag == -1):
                        datatemp['trade_type'] = "S"
                        tradelist.append(datatemp.loc[dataindex])
                        break  # 一旦找到卖出信号，不再检查其他策略

    # sort
    topN = topN if len(tradelist)>topN else len(tradelist)

    return tradelist[:topN]


def run_strategy(tradedata, strategies=None):
    """
    运行策略测试
    
    Args:
        tradedata: 交易数据字典
        strategies: 策略配置列表，每个元素为字典，包含以下字段：
            - name: 策略名称
            - func: 策略函数
            - params: 策略参数字典
            - enabled: 是否启用
    
    Returns:
        处理后的交易数据字典
    """
    # 默认策略配置
    if strategies is None:
        strategies = [
            {
                'name': 'rsrs_stag',
                'func': rsrs.rsrs_stag_process,
                'params': {},
                'enabled': True
            }
        ]
    
    for tradedatakey in tqdm(tradedata.keys()):
        tradedata[tradedatakey] = tradedata[tradedatakey].dropna()
        
        # 应用所有启用的策略
        for strategy in strategies:
            if strategy['enabled']:
                try:
                    tradedata[tradedatakey] = strategy['func'](tradedata[tradedatakey], **strategy['params'])
                except Exception as e:
                    print(f"策略 {strategy['name']} 执行失败: {e}")

    return tradedata


def search_data(tradedata, search_date):
    return_data = None
    for tdkey in tradedata.keys():
        tempdata = tradedata[tdkey]
        search_result = tempdata[tempdata["trade_date"]==search_date]
        if return_data is None:
            return_data = search_result
        else:
            return_data.append(search_result, ignore_index=True)

    return return_data



if __name__ == '__main__':
    test_account = account('test', 1000000)
    # test_account.show()
    dataone = ["002508.SZ"]
    datarow = ["601688.SH","601800.SH","601818.SH","601857.SH","601888.SH",]
    datalist = ["600016.SH","600028.SH","600029.SH","600031.SH","600036.SH",
            "600048.SH","600104.SH","600196.SH","600276.SH","600519.SH",
            "600585.SH","600703.SH","600837.SH","601111.SH","601166.SH",
            "601186.SH","601211.SH","601288.SH","601318.SH","601328.SH",
            "601336.SH","601398.SH","601601.SH","601628.SH","601668.SH",
            "601688.SH","601800.SH","601818.SH","601857.SH","601888.SH",
            ]
    dp_handle = data_process(dataone,
                         "2016-01-01", "2022-05-31", data_savedir="./tmp_test/")
    tradedata = dp_handle.data_load(restore="pre")
    
    # 策略配置示例
    # 示例1: 仅使用rsrs_stag策略
    # strategies = [
    #     {
    #         'name': 'rsrs_stag',
    #         'func': rsrs.rsrs_stag_process,
    #         'params': {'N': 18, 'buy_thre': 1.0, 'sell_thre': 0.8},
    #         'enabled': True
    #     }
    # ]
    
    # 示例2: 仅使用rsrs_standard策略
    # strategies = [
    #     {
    #         'name': 'rsrs_standard',
    #         'func': rsrs.rsrs_standard_process,
    #         'params': {'N': 18, 'M': 600, 'buy_thre': 0.7, 'sell_thre': -0.7},
    #         'enabled': True
    #     }
    # ]
    
    # 示例3: 组合使用两种策略（注意：实际组合策略可能需要更复杂的逻辑）
    strategies = [
        {
            'name': 'rsrs_stag',
            'func': rsrs.rsrs_stag_process,
            'params': {'N': 18, 'buy_thre': 1.0, 'sell_thre': 0.8},
            'enabled': True
        },
        {
            'name': 'rsrs_standard',
            'func': rsrs.rsrs_standard_process,
            'params': {'N': 18, 'M': 600, 'buy_thre': 0.7, 'sell_thre': -0.7},
            'enabled': True
        }
    ]
    
    tradedata = run_strategy(tradedata, strategies)
    # for tradedatakey in tradedata.keys():
    #     print(tradedata[tradedatakey].head(10))
    
    test_date = tradedata[list(tradedata.keys())[0]]["trade_date"]
    # print(test_date)
    topN = 5
    datecount = 0
    
    # 策略信号配置
    strategy_signals = [
        # {
        #     'name': 'rsrs_stag',
        #     'buy_signal': 'rsrs_flag',
        #     'sell_signal': 'rsrs_flag'
        # },
        {
            'name': 'rsrs_standard',
            'buy_signal': 'rsrs_std_flag',
            'sell_signal': 'rsrs_std_flag'
        }
    ]
    
    for dateitem in tqdm(test_date):
        topN_tradelist = make_tradelist(dateitem, tradedata, topN, strategy_signals)
        for tarde_item in topN_tradelist:
            # print(tarde_item)
            # update trade table
            updateitem =tarde_item[["trade_date","trade_type","ts_code","open","high","low","close","pct_chg"]]
            # print(updateitem)
            updateitem["cost_price"] = updateitem["close"]
            updateitem["quality"] = 100

            # print(updateitem)
            updateitem_dict = updateitem.to_dict()
            # print(updateitem_dict)
            test_account.update_trade(updateitem_dict)
            
            # add tarde log
            # update account
        
        datecount +=1
        if (datecount%180==0):
            tqdm.write(f"datecount {datecount} {dateitem}")
            test_account.show()
            
    test_account.save_trade_history_to_excel()
    test_account.show()
    
    # 绘制策略买卖点图表
    print("\n开始生成策略买卖点可视化图表...")
    visualizer = StrategyVisualizer()
    
    # 为每只股票绘制策略信号图
    chart_dir = "./strategy_charts/"
    import os
    os.makedirs(chart_dir, exist_ok=True)
    
    for ts_code, data in tradedata.items():
        try:
            # 确定使用的信号列
            signal_col = 'rsrs_flag'  # 默认信号列
            if 'rsrs_flag' not in data.columns and 'rsrs_std_flag' in data.columns:
                signal_col = 'rsrs_std_flag'
            
            if signal_col in data.columns:
                save_path = os.path.join(chart_dir, f'{ts_code}_signals.png')
                visualizer.plot_with_signals(
                    data,
                    buy_col=signal_col,
                    sell_col=signal_col,
                    title=f'{ts_code} Strategy Signals',
                    save_path=save_path,
                    auto_figsize=True,
                    max_days=600
                )
        except Exception as e:
            tqdm.write(f"绘制 {ts_code} 图表时出错: {e}")
    
    # 根据实际交易历史绘制买卖点
    if not test_account.trade_history.empty:
        tqdm.write("\n生成交易历史图表...")
        plot_trade_history(
            test_account.trade_history,
            tradedata,
            save_dir=os.path.join(chart_dir, 'trades/'),
            max_days=600
        )
    
    tqdm.write(f"\n图表已保存至: {chart_dir}")

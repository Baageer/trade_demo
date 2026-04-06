import sys
import os
import akshare as ak
import pandas as pd
import numpy as np
import matplotlib
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import mplfinance as mpf
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QPushButton, QListWidget, QLabel, QDialog, QFormLayout, 
    QDateEdit, QLineEdit, QDoubleSpinBox, QMessageBox, QComboBox, QLabel
)
from PyQt5.QtCore import QDate, Qt

from KLineWidget import KLineWidget
from SearchDialog import SearchDialog
from BacktestDialog import BacktestDialog
from EnhancedBacktestDialog import EnhancedBacktestDialog
from BacktestResultWidget import BacktestResultWidget


# 检测系统中是否有 SimHei 字体
has_simhei = any('SimHei' in font.name for font in matplotlib.font_manager.fontManager.ttflist)

if has_simhei:
    plt.rcParams['font.sans-serif'] = ['SimHei']  # 设置默认字体为黑体
else:
    # 在 macOS 上使用替代字体
    plt.rcParams['font.sans-serif'] = ['WenQuanYi Micro Hei', 'Heiti TC', 'Arial Unicode MS']
plt.rcParams["axes.unicode_minus"] = False  # 正确显示负号



class StockAnalyzer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("分析工具")
        self.resize(1200, 800)
        
        # 存储数据
        self.stock_data = None
        self.search_results = []
        
        # 创建主布局
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        # 顶部按钮布局
        button_layout = QHBoxLayout()
        self.search_button = QPushButton("搜索")
        self.backtest_button = QPushButton("简单回测")
        self.advanced_backtest_button = QPushButton("高级回测")
        button_layout.addWidget(self.search_button)
        button_layout.addWidget(self.backtest_button)
        button_layout.addWidget(self.advanced_backtest_button)
        
        # 添加技术指标下拉框
        indicator_label = QLabel("技术指标:")
        button_layout.addWidget(indicator_label)
        self.indicator_combo = QComboBox()
        self.indicator_combo.addItems(["无", "MACD", "KDJ", "RSI"])
        self.indicator_combo.setCurrentIndex(1)  # 默认选择MACD
        self.indicator_combo.currentIndexChanged.connect(self.on_indicator_changed)
        button_layout.addWidget(self.indicator_combo)
        
        # 添加辅助线下拉框
        auxiliary_label = QLabel("辅助线:")
        button_layout.addWidget(auxiliary_label)
        self.auxiliary_combo = QComboBox()
        self.auxiliary_combo.addItems(["无", "布尔线", "包络线"])
        self.auxiliary_combo.currentIndexChanged.connect(self.on_auxiliary_changed)
        button_layout.addWidget(self.auxiliary_combo)
        
        main_layout.addLayout(button_layout)
        
        # 中间内容布局
        content_layout = QHBoxLayout()
        
        # 左侧搜索结果列表
        self.result_list = QListWidget()
        content_layout.addWidget(self.result_list, 1)
        
        # 右侧标签页区域
        from PyQt5.QtWidgets import QTabWidget
        self.tab_widget = QTabWidget()
        self.tab_widget.setMinimumHeight(400)
        
        # K线图标签页
        self.kline_tab = QWidget()
        kline_tab_layout = QVBoxLayout(self.kline_tab)
        self.kline_canvas = KLineWidget(self)
        kline_tab_layout.addWidget(self.kline_canvas)
        
        # 回测结果标签页
        self.backtest_result_tab = QWidget()
        self.backtest_result_widget = BacktestResultWidget(self)
        backtest_tab_layout = QVBoxLayout(self.backtest_result_tab)
        backtest_tab_layout.addWidget(self.backtest_result_widget)
        
        # 添加标签页
        self.tab_widget.addTab(self.kline_tab, "K线图")
        self.tab_widget.addTab(self.backtest_result_tab, "回测结果")
        
        content_layout.addWidget(self.tab_widget, 3)
        
        main_layout.addLayout(content_layout)
        
        # 连接信号
        self.search_button.clicked.connect(self.show_search_dialog)
        self.backtest_button.clicked.connect(self.show_backtest_dialog)
        self.advanced_backtest_button.clicked.connect(self.show_advanced_backtest_dialog)
        self.result_list.itemClicked.connect(self.on_item_clicked)
    
    def show_search_dialog(self):
        dialog = SearchDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            start_date, end_date, symbol = dialog.get_data()
            if not symbol:
                QMessageBox.warning(self, "警告", "请输入标的代码")
                return
            symbol = symbol.strip()
            self.search_stock_data(start_date, end_date, symbol)
    
    def show_backtest_dialog(self):
        dialog = BacktestDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            start_date, end_date, capital = dialog.get_data()
            self.run_backtest(start_date, end_date, capital)
    
    def show_advanced_backtest_dialog(self):
        dialog = EnhancedBacktestDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            config = dialog.get_config()
            self.run_advanced_backtest(config)
    
    def search_stock_data(self, start_date, end_date, symbol):
        try:
            # 使用akshare获取股票数据
            savedir = "../tmp_akshare/price_data_hist/"
            if not os.path.exists(savedir):
                os.makedirs(savedir)
            
            save_start = "20050101"
            save_end = "20241231"
            savefile = savedir + symbol + "_" + save_start + "_" + save_end + ".csv"

            data = None
            # 如果本地没有文件，从akshare获取数据并保存到本地
            # 如果本地有文件，直接读取本地文件
            if not os.path.exists(savefile):
                data = ak.stock_zh_a_hist(symbol=symbol, period="daily", start_date=save_start, end_date=save_end, adjust="qfq")
                data.to_csv(savefile)
            else:
                str_cols = ['日期', '股票代码']
                dtype_dict = {col: str for col in str_cols}
                data = pd.read_csv(savefile, index_col=0, parse_dates=True, dtype=dtype_dict, date_format='%Y-%m-%d')
            # print(data.head())
            self.stock_data = data[(pd.to_datetime(data['日期']) >= pd.to_datetime(start_date)) & 
                        (pd.to_datetime(data['日期']) <= pd.to_datetime(end_date))]

            # print(self.stock_data)
            # print(symbol, start_date, end_date)
            # 保存搜索结果
            result_item = f"{symbol} - {start_date} 至 {end_date}"
            self.search_results.append((result_item, self.stock_data))
            
            # 更新结果列表
            self.result_list.addItem(result_item)
            
            # 显示成功信息
            QMessageBox.information(self, "成功", f"已获取{symbol}的K线数据")
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"获取数据失败: {str(e)}")
    
    def on_item_clicked(self, item):
        # 获取选中的数据
        for result_item, data in self.search_results:
            if result_item == item.text():
                # 更新K线图
                self.kline_canvas.update_kline(data)
                break
    
    def on_indicator_changed(self, index):
        # 获取选中的指标
        selected_indicator = self.indicator_combo.currentText()
        # 设置K线画布的指标类型
        self.kline_canvas.selected_indicator = selected_indicator
        # 如果有当前数据，重新绘制K线图
        if hasattr(self.kline_canvas, 'current_data') and self.kline_canvas.current_data is not None:
            self.kline_canvas.update_kline(self.kline_canvas.current_data)
    
    def on_auxiliary_changed(self, index):
        # 获取选中的辅助线
        selected_auxiliary = self.auxiliary_combo.currentText()
        # 设置K线画布的辅助线类型
        self.kline_canvas.selected_auxiliary = selected_auxiliary
        # 如果有当前数据，重新绘制K线图
        if hasattr(self.kline_canvas, 'current_data') and self.kline_canvas.current_data is not None:
            self.kline_canvas.update_kline(self.kline_canvas.current_data)
    
    def run_backtest(self, start_date, end_date, capital):
        try:
            # 简化的回测逻辑
            # 这里可以根据实际需求实现更复杂的回测策略
            if self.stock_data is None or self.stock_data.empty:
                QMessageBox.warning(self, "警告", "请先获取股票数据")
                return
            
            # 筛选日期范围内的数据
            mask = (self.stock_data['日期'] >= start_date) & (self.stock_data['日期'] <= end_date)
            filtered_data = self.stock_data.loc[mask]
            if filtered_data.empty:
                QMessageBox.warning(self, "警告", "所选日期范围内无数据")
                return
            
            # 简单策略：买入持有
            initial_price = filtered_data['开盘'].iloc[0]
            final_price = filtered_data['收盘'].iloc[-1]
            shares = capital / initial_price
            final_value = shares * final_price
            profit = final_value - capital
            profit_rate = (profit / capital) * 100
            
            # 显示回测结果
            result_text = f"回测结果:\n" \
                          f"起始资金: {capital:.2f}元\n" \
                          f"最终资金: {final_value:.2f}元\n" \
                          f"盈利: {profit:.2f}元\n" \
                          f"收益率: {profit_rate:.2f}%"
            
            QMessageBox.information(self, "回测完成", result_text)
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"回测失败: {str(e)}")
    
    def run_advanced_backtest(self, config):
        try:
            import pandas as pd
            import sys
            sys.path.append('..')
            from choose_timing import choose_timing
            
            # 提取配置
            strategy_name = config['strategy']
            params = config['params']
            start_date = config['start_date']
            end_date = config['end_date']
            symbol = config['symbol']
            capital = config['capital']
            show_signal = config['show_signal']
            
            # 确保有股票数据
            if self.stock_data is None or self.stock_data.empty:
                if not symbol:
                    QMessageBox.warning(self, "警告", "请先获取股票数据或在回测配置中指定股票代码")
                    return
                # 如果指定了股票代码，获取数据
                self.search_stock_data(start_date, end_date, symbol)
            
            # 将日期格式转换为 yyyy-mm-dd 以匹配数据格式
            start_date_formatted = pd.to_datetime(start_date, format='%Y%m%d').strftime('%Y-%m-%d')
            end_date_formatted = pd.to_datetime(end_date, format='%Y%m%d').strftime('%Y-%m-%d')
            
            # 筛选日期范围内的数据
            mask = (self.stock_data['日期'] >= start_date_formatted) & (self.stock_data['日期'] <= end_date_formatted)
            filtered_data = self.stock_data.loc[mask]

            if filtered_data.empty:
                QMessageBox.warning(self, "警告", "所选日期范围内无数据")
                return
            
            # 计算移动平均线（如果需要）
            data = filtered_data.copy()
            if 'ma_short' in params:
                data[f'ma{params["ma_short"]}'] = data['收盘'].rolling(params['ma_short']).mean()
            if 'ma_long' in params:
                data[f'ma{params["ma_long"]}'] = data['收盘'].rolling(params['ma_long']).mean()
            print("self.choose_timing")
            # 初始化择时器
            timing = choose_timing()
            print("strategy_name")
            # 执行策略
            if strategy_name == "MA趋势策略":
                ma1 = f"ma{params['ma_short']}"
                ma2 = f"ma{params['ma_long']}"
                result_data = timing.ma_trend_price(
                    data, 
                    ma1=ma1, 
                    ma2=ma2, 
                    threshold_build=params['threshold_build'],
                    threshold_hold=params['threshold_hold']
                )
            elif strategy_name == "RSRS策略":
                result_data = timing.rsrs(data)
            elif strategy_name == "突破策略":
                ma1 = f"ma{params['ma_short']}"
                ma2 = f"ma{params['ma_long']}"
                result_data = timing.break_through(
                    data, 
                    ma1=ma1, 
                    ma2=ma2
                )
            else:
                QMessageBox.warning(self, "警告", "未知策略类型")
                return
            print("self.calculate_backtest_result")
            # 生成回测结果
            backtest_result = self.calculate_backtest_result(result_data, capital)
            # print(backtest_result)
            # 准备信号数据
            signals = pd.DataFrame()
            signals['buy_signal'] = (result_data['build'] == 1).astype(int)
            signals['sell_signal'] = (result_data['build'] == -1).astype(int)
            print("self.update_results")
            # 更新回测结果显示
            self.backtest_result_widget.update_results(
                backtest_result, 
                price_data=result_data, 
                signals=signals
            )
            
            # 切换到回测结果标签页
            self.tab_widget.setCurrentWidget(self.backtest_result_tab)
            
            QMessageBox.information(self, "回测完成", f"{strategy_name}回测完成！")
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"回测失败: {str(e)}")
    
    def calculate_backtest_result(self, data, initial_capital):
        """计算回测结果"""
        import numpy as np
        import pandas as pd
        
        # 初始化回测结果
        result = {
            'total_return': 0,
            'annual_return': 0,
            'sharpe_ratio': 0,
            'max_drawdown': 0,
            'win_rate': 0,
            'profit_factor': 0,
            'total_trades': 0,
            'avg_holding_days': 0,
            'equity_curve': [],
            'drawdown': [],
            'trade_records': []
        }
        
        # 模拟交易
        capital = initial_capital
        position = 0
        trades = []
        equity_curve = [initial_capital]
        
        for i in range(1, len(data)):
            date = data.iloc[i]['日期']
            close_price = data.iloc[i]['收盘']
            signal = data.iloc[i]['build']
            
            # 买入信号
            if signal == 1 and position == 0:
                position = capital / close_price
                capital = 0
                trades.append({
                    'date': date,
                    'type': '买入',
                    'price': close_price,
                    'quantity': position
                })
            # 卖出信号
            elif signal == -1 and position > 0:
                capital = position * close_price
                trades.append({
                    'date': date,
                    'type': '卖出',
                    'price': close_price,
                    'quantity': position,
                    'pnl': capital - initial_capital if len(trades) == 1 else capital - trades[-2]['price'] * position
                })
                position = 0
            
            # 计算当前资产
            current_value = capital + (position * close_price if position > 0 else 0)
            equity_curve.append(current_value)
        
        # 计算指标
        if equity_curve:
            # 总收益率
            total_return = (equity_curve[-1] - initial_capital) / initial_capital
            result['total_return'] = total_return
            
            # 年化收益率（假设一年252个交易日）
            days = len(data)
            if days > 0:
                annual_return = (1 + total_return) ** (252 / days) - 1
                result['annual_return'] = annual_return
            
            # 夏普比率（简化计算）
            returns = np.diff(equity_curve) / equity_curve[:-1]
            if len(returns) > 0:
                sharpe_ratio = np.mean(returns) / (np.std(returns) + 1e-9) * np.sqrt(252)
                result['sharpe_ratio'] = sharpe_ratio
            
            # 最大回撤
            peak = np.maximum.accumulate(equity_curve)
            drawdown = (equity_curve - peak) / peak
            max_drawdown = np.min(drawdown)
            result['max_drawdown'] = max_drawdown
            result['drawdown'] = drawdown
            result['equity_curve'] = equity_curve
        
        # 交易记录和相关指标
        if trades:
            result['total_trades'] = len(trades) // 2  # 每笔完整交易包含买入和卖出
            
            # 计算胜率和盈亏比
            winning_trades = [t for t in trades if t.get('pnl', 0) > 0]
            losing_trades = [t for t in trades if t.get('pnl', 0) < 0]
            
            if winning_trades or losing_trades:
                win_rate = len(winning_trades) / (len(winning_trades) + len(losing_trades))
                result['win_rate'] = win_rate
                
                total_win = sum(t['pnl'] for t in winning_trades)
                total_loss = abs(sum(t['pnl'] for t in losing_trades))
                if total_loss > 0:
                    profit_factor = total_win / total_loss
                    result['profit_factor'] = profit_factor
            
            result['trade_records'] = pd.DataFrame(trades)
        
        return result

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = StockAnalyzer()
    window.show()
    sys.exit(app.exec_())
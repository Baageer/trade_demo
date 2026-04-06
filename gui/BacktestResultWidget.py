from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager
from matplotlib.figure import Figure

# 设置中文字体
# 检测系统中是否有 SimHei 字体
has_simhei = any('SimHei' in font.name for font in matplotlib.font_manager.fontManager.ttflist)

if has_simhei:
    plt.rcParams['font.sans-serif'] = ['SimHei']  # 设置默认字体为黑体
else:
    # 在 macOS 上使用替代字体
    plt.rcParams['font.sans-serif'] = ['WenQuanYi Micro Hei', 'Heiti TC', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QTableWidget,
    QTableWidgetItem, QLabel, QFormLayout, QGroupBox, QPushButton
)
from PyQt5.QtCore import Qt

from KLineWidget import KLineWidget
import sys
sys.path.append('..')
from strategy_visualization import StrategyVisualizer


class BacktestResultWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        # 存储数据
        self.backtest_result = None
        self.price_data = None
        self.signals = None

        # 主布局：左侧图表区域，右侧KPI面板
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(5, 5, 5, 5)

        # 左侧：选项卡图表区域
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)

        # 选项卡显示不同类型的结果
        self.tab_widget = QTabWidget()

        # 选项卡1：净值曲线和回撤图
        self.equity_tab = QWidget()
        self.equity_layout = QVBoxLayout(self.equity_tab)

        # 创建净值曲线画布
        self.equity_canvas = FigureCanvas(Figure(figsize=(10, 6)))
        self.equity_toolbar = NavigationToolbar(self.equity_canvas, self)
        self.equity_layout.addWidget(self.equity_toolbar)
        self.equity_layout.addWidget(self.equity_canvas)

        # 选项卡2：交易信号叠加K线图
        self.signal_tab = QWidget()
        self.signal_layout = QVBoxLayout(self.signal_tab)
        self.kline_widget = KLineWidget(self)  # 复用现有K线组件
        self.signal_layout.addWidget(self.kline_widget)

        # 选项卡3：交易记录
        self.trades_tab = QWidget()
        self.trades_layout = QVBoxLayout(self.trades_tab)
        self.trades_table = QTableWidget()
        self.trades_table.setColumnCount(6)
        self.trades_table.setHorizontalHeaderLabels([
            "日期", "类型", "代码", "价格", "数量", "盈亏"
        ])
        self.trades_layout.addWidget(self.trades_table)

        # 添加选项卡
        self.tab_widget.addTab(self.equity_tab, "净值曲线")
        self.tab_widget.addTab(self.signal_tab, "交易信号")
        self.tab_widget.addTab(self.trades_tab, "交易记录")

        left_layout.addWidget(self.tab_widget)

        # 右侧：KPI面板
        self.kpi_panel = QGroupBox("绩效指标")
        self.kpi_layout = QFormLayout(self.kpi_panel)

        # KPI指标标签
        self.kpi_labels = {
            '总收益率': QLabel("0.00%"),
            '年化收益率': QLabel("0.00%"),
            '夏普比率': QLabel("0.00"),
            '最大回撤': QLabel("0.00%"),
            '胜率': QLabel("0.00%"),
            '盈亏比': QLabel("0.00"),
            '总交易次数': QLabel("0"),
            '平均持仓天数': QLabel("0")
        }

        # 添加KPI到布局
        for name, label in self.kpi_labels.items():
            label.setAlignment(Qt.AlignRight)
            self.kpi_layout.addRow(f"{name}:", label)

        # 添加导出按钮
        export_button = QPushButton("导出结果")
        export_button.clicked.connect(self.export_results)
        self.kpi_layout.addRow(export_button)

        main_layout.addWidget(left_widget, 3)  # 左侧占3/4
        main_layout.addWidget(self.kpi_panel, 1)  # 右侧占1/4

    def update_results(self, backtest_result, price_data=None, signals=None):
        """更新回测结果显示"""
        self.backtest_result = backtest_result
        self.price_data = price_data
        self.signals = signals
        print("plot_equity_and_drawdown")
        # 更新净值曲线和回撤图
        self.plot_equity_and_drawdown()

        # 更新交易信号K线图
        print("update_signal_kline")
        if price_data is not None and signals is not None:
            self.update_signal_kline()

        # 更新交易记录表格
        print("update_trades_table")
        self.update_trades_table()

        # 更新KPI面板
        print("update_kpi_panel")
        self.update_kpi_panel()

    def plot_equity_and_drawdown(self):
        """在同一图表中绘制净值曲线和回撤图"""
        if self.backtest_result is None:
            return

        # 清除现有图形
        fig = self.equity_canvas.figure
        fig.clear()

        # 创建两个子图
        ax1 = fig.add_subplot(2, 1, 1)  # 净值曲线
        ax2 = fig.add_subplot(2, 1, 2)  # 回撤图

        # 从回测结果中提取数据
        # 注意：这里假设backtest_result包含equity_curve和drawdown数据
        # 实际实现需要根据具体的回测结果格式调整

        # 示例数据（需要根据实际回测结果替换）
        if 'equity_curve' in self.backtest_result:
            equity_data = self.backtest_result['equity_curve']
            
            # 检查price_data是否可用，用于获取日期
            if hasattr(self, 'price_data') and self.price_data is not None:
                # 使用price_data中的日期
                price_dates = pd.to_datetime(self.price_data['日期'])
                # 确保日期长度与equity_curve长度匹配
                if len(price_dates) == len(equity_data):
                    dates = price_dates
                elif len(price_dates) == len(equity_data) - 1:
                    # 如果equity_curve比price_dates长1（因为包含初始资金），则在开头添加一个日期
                    # 使用第一个日期作为初始日期
                    if len(price_dates) > 0:
                        initial_date = price_dates.iloc[0]
                        dates = pd.concat([pd.Series([initial_date]), price_dates], ignore_index=True)
                    else:
                        dates = range(len(equity_data))
                else:
                    # 如果长度差异较大，使用范围
                    dates = range(len(equity_data))
            else:
                # 如果没有price_data，使用范围
                dates = range(len(equity_data))
                
            ax1.plot(dates, equity_data, 'b-', linewidth=2, label='净值曲线')
            ax1.set_ylabel('净值', fontsize=12)
            ax1.set_title('净值曲线', fontsize=14)
            ax1.grid(True, alpha=0.3)
            ax1.legend()

            # 计算回撤（如果未提供）
            if 'drawdown' not in self.backtest_result:
                peak = np.maximum.accumulate(equity_data)
                drawdown = (equity_data - peak) / peak * 100
            else:
                drawdown = self.backtest_result['drawdown']

            ax2.fill_between(dates, 0, drawdown, color='red', alpha=0.3)
            ax2.plot(dates, drawdown, 'r-', linewidth=1)
            ax2.set_ylabel('回撤 (%)', fontsize=12)
            ax2.set_xlabel('日期', fontsize=12)
            ax2.set_title('回撤分析', fontsize=14)
            ax2.grid(True, alpha=0.3)

            # 标记最大回撤
            max_dd_idx = np.argmin(drawdown)
            datas_index = dates.index[max_dd_idx]
            if len(dates) > max_dd_idx:
                ax2.annotate(f'最大回撤: {drawdown[max_dd_idx]:.2f}%',
                           xy=(dates[datas_index], drawdown[max_dd_idx]),
                           xytext=(dates[datas_index], drawdown[max_dd_idx] - 5),
                           arrowprops=dict(arrowstyle='->', color='black'),
                           fontsize=10)

        # 调整布局
        # fig.tight_layout()
        self.equity_canvas.draw()

    def update_signal_kline(self):
        """在K线图上叠加买卖信号"""
        if self.price_data is None or self.signals is None:
            return

        # 合并价格数据和信号
        combined_data = self.price_data.copy()

        # 添加信号列
        if 'buy_signal' in self.signals.columns:
            combined_data['buy_signal'] = self.signals['buy_signal']
        if 'sell_signal' in self.signals.columns:
            combined_data['sell_signal'] = self.signals['sell_signal']

        # 使用StrategyVisualizer生成带有信号的K线图
        viz = StrategyVisualizer()
        
        # 准备数据
        plot_data = combined_data.copy()
        plot_data['trade_date'] = plot_data['日期']
        plot_data['open'] = plot_data['开盘']
        plot_data['high'] = plot_data['最高']
        plot_data['low'] = plot_data['最低']
        plot_data['close'] = plot_data['收盘']
        plot_data['volume'] = plot_data['成交量'] if '成交量' in plot_data.columns else 0
        
        # 清除K线图画布
        self.kline_widget.canvas.figure.clear()
        
        # 绘制带有信号的K线图
        fig, axes = viz.plot_with_signals(
            plot_data,
            buy_col='buy_signal',
            sell_col='sell_signal',
            title='交易信号',
            auto_figsize=True,
            max_days=600
        )
        
        # 将绘制的图形转移到K线图画布
        self.kline_widget.canvas.figure = fig
        self.kline_widget.canvas.draw()

    def update_trades_table(self):
        """更新交易记录表格"""
        if self.backtest_result is None or 'trade_records' not in self.backtest_result:
            return

        trade_records = self.backtest_result['trade_records']

        # 清空表格
        self.trades_table.setRowCount(0)

        # 填充交易记录
        if isinstance(trade_records, pd.DataFrame) and not trade_records.empty:
            self.trades_table.setRowCount(len(trade_records))

            for i, (_, row) in enumerate(trade_records.iterrows()):
                # 根据实际数据结构调整字段名
                date = str(row.get('date', row.get('trade_date', '')))
                trade_type = row.get('type', row.get('trade_type', ''))
                symbol = row.get('symbol', row.get('ts_code', ''))
                price = row.get('price', row.get('cost_price', 0))
                quantity = row.get('quantity', row.get('qty', 0))
                pnl = row.get('pnl', row.get('profit_loss', 0))

                self.trades_table.setItem(i, 0, QTableWidgetItem(date))
                self.trades_table.setItem(i, 1, QTableWidgetItem(trade_type))
                self.trades_table.setItem(i, 2, QTableWidgetItem(symbol))
                self.trades_table.setItem(i, 3, QTableWidgetItem(f"{price:.2f}"))
                self.trades_table.setItem(i, 4, QTableWidgetItem(f"{quantity:.0f}"))
                self.trades_table.setItem(i, 5, QTableWidgetItem(f"{pnl:.2f}"))

        # 调整列宽
        self.trades_table.resizeColumnsToContents()

    def update_kpi_panel(self):
        """更新KPI面板"""
        if self.backtest_result is None:
            return

        # 从回测结果中提取KPI指标
        # 根据实际回测结果格式调整字段名
        kpi_data = {
            '总收益率': self.backtest_result.get('total_return', 0) * 100,
            '年化收益率': self.backtest_result.get('annual_return', 0) * 100,
            '夏普比率': self.backtest_result.get('sharpe_ratio', 0),
            '最大回撤': self.backtest_result.get('max_drawdown', 0) * 100,
            '胜率': self.backtest_result.get('win_rate', 0) * 100,
            '盈亏比': self.backtest_result.get('profit_factor', 0),
            '总交易次数': self.backtest_result.get('total_trades', 0),
            '平均持仓天数': self.backtest_result.get('avg_holding_days', 0)
        }

        # 更新标签显示
        for name, label in self.kpi_labels.items():
            if name in kpi_data:
                value = kpi_data[name]
                if '率' in name or '撤' in name:
                    label.setText(f"{value:.2f}%")
                elif name in ['夏普比率', '盈亏比']:
                    label.setText(f"{value:.2f}")
                else:
                    label.setText(f"{value:.0f}")

    def export_results(self):
        """导出回测结果"""
        # 这里可以添加导出功能，如保存图表、数据到文件
        # 暂时用打印代替
        print("导出功能待实现")

    def clear_results(self):
        """清除所有结果显示"""
        # 清除图表
        self.equity_canvas.figure.clear()
        self.equity_canvas.draw()

        # 清除K线图
        self.kline_widget.current_data = None
        self.kline_widget.canvas.figure.clear()
        self.kline_widget.canvas.draw()

        # 清除表格
        self.trades_table.setRowCount(0)

        # 重置KPI标签
        for label in self.kpi_labels.values():
            label.setText("0.00%" if '%' in label.text() else "0.00")

        # 清除数据引用
        self.backtest_result = None
        self.price_data = None
        self.signals = None
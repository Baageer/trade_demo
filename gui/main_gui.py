import sys
import os
import akshare as ak
import pandas as pd
import numpy as np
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


# 设置matplotlib中文字体
plt.rcParams["font.family"] = ["SimHei", ] #"WenQuanYi Micro Hei", "Heiti TC"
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
        self.backtest_button = QPushButton("回测")
        button_layout.addWidget(self.search_button)
        button_layout.addWidget(self.backtest_button)
        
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
        
        # 右侧K线显示区域
        self.kline_canvas = KLineWidget(self)
        content_layout.addWidget(self.kline_canvas, 3)
        
        main_layout.addLayout(content_layout)
        
        # 连接信号
        self.search_button.clicked.connect(self.show_search_dialog)
        self.backtest_button.clicked.connect(self.show_backtest_dialog)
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

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = StockAnalyzer()
    window.show()
    sys.exit(app.exec_())
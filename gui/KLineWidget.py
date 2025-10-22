from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar
import numpy as np

from matplotlib.figure import Figure
import pandas as pd
import mplfinance as mpf
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QPushButton, QListWidget, QLabel, QDialog, QFormLayout, 
    QDateEdit, QLineEdit, QDoubleSpinBox, QMessageBox
)
from PyQt5.QtCore import QDate, Qt


class KLineWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.ctrl_pressed = False
        # 创建K线画布
        self.canvas = FigureCanvas(Figure(figsize=(10, 6), dpi=100))
        layout.addWidget(self.canvas)
        
        # 添加导航工具条，提供放大、缩小、拖动等功能
        self.toolbar = NavigationToolbar(self.canvas, self)
        layout.addWidget(self.toolbar)
        
        # 保存当前的K线数据，用于更新
        self.current_data = None
        self.current_axes = []
        self.macd_data = None  # 用于存储MACD数据
        self.show_macd = True  # 控制是否显示MACD指标
        
        # 连接鼠标事件，实现Ctrl+鼠标滑轮放大缩小
        self.canvas.mpl_connect('scroll_event', self.on_scroll)

    # 计算指数移动平均线
    def calculate_ema(self, data, period):
        if len(data) < period:
            return []
        # 使用numpy计算EMA
        ema = np.zeros_like(data, dtype=float)
        ema[period-1] = np.mean(data[:period])
        multiplier = 2.0 / (period + 1.0)
        for i in range(period, len(data)):
            ema[i] = (data[i] - ema[i-1]) * multiplier + ema[i-1]
        return ema
    
    # 计算MACD指标
    def calculate_macd(self, close_prices, fast_period=12, slow_period=26, signal_period=9):
        if len(close_prices) < slow_period:
            return None
        
        # 计算EMA
        fast_ema = self.calculate_ema(close_prices, fast_period)
        slow_ema = self.calculate_ema(close_prices, slow_period)
        
        # 计算DIF、DEA和MACD柱状图
        macd_data = []
        for i in range(slow_period - 1, len(close_prices)):
            dif = fast_ema[i] - slow_ema[i]
            macd_data.append(dif)
        
        # 计算DEA
        dea = self.calculate_ema(np.array(macd_data), signal_period)
        
        # 计算MACD柱状图
        hist = [(dif - dea_val) * 2 for dif, dea_val in zip(macd_data[signal_period-1:], dea)]
        
        # 对齐数据长度
        start_idx = slow_period - 1 + signal_period - 1
        return {
            'dif': macd_data[signal_period-1:],
            'dea': dea,
            'hist': hist,
            'start_index': start_idx
        }
    
    # 设置K线数据并计算MACD
    def set_kline_data(self, kline_data):
        self.kline_data = kline_data
        # 假设close_prices是从kline_data中提取的收盘价列表
        close_prices = [item['close'] for item in kline_data]
        self.macd_data = self.calculate_macd(close_prices)
        self.update()  # 触发重绘


    def update_kline(self, data):
        # 保存数据用于可能的刷新操作
        self.current_data = data
        
        # 清除当前图形
        self.canvas.figure.clear()
        self.current_axes = []  # 清空之前的axes引用
        
        if data is not None and not data.empty:
            # 转换data为mplfinance需要的格式
            data.index = pd.to_datetime(data['日期'])
            ohlc = data[['开盘', '最高', '最低', '收盘', '成交量']]
            ohlc.columns = ['Open', 'High', 'Low', 'Close', 'Volume']
            
            # 创建两个子图，一个用于K线，一个用于成交量
            ax1 = self.canvas.figure.add_axes([0.1, 0.3, 0.85, 0.6])  # K线图区域
            ax2 = self.canvas.figure.add_axes([0.1, 0.1, 0.85, 0.2])  # 成交量区域
            
            self.current_axes = [ax1, ax2]  # 保存axes引用用于同步缩放

            # 使用mplfinance绘制K线图
            mpf.plot(ohlc, type='candle', ax=ax1, volume=ax2, 
                     datetime_format='%Y-%m-%d', 
                     show_nontrading=False)
            
            # 启用鼠标交互功能
            self.canvas.figure.subplots_adjust(bottom=0.2)

            # 为子图添加事件处理，确保联动缩放
            for ax in self.current_axes:
                ax.set_navigate(True)
                ax.set_navigate_mode('PAN')
        else:
            ax = self.canvas.figure.add_subplot(111)
            ax.text(0.5, 0.5, '暂无数据', ha='center', va='center', transform=ax.transAxes)
        
        self.canvas.figure.tight_layout()
        self.canvas.draw()

    # 重写键盘按下事件
    def keyPressEvent(self, event):
        print(f"Key pressed: {event.key()}")
        if event.key() == Qt.Key_Control:
            print("Ctrl pressed")
            self.ctrl_pressed = True
        # 确保其他按键事件能正常处理
        super(KLineWidget, self).keyPressEvent(event)
    
    # 重写键盘释放事件
    def keyReleaseEvent(self, event):
        if event.key() == Qt.Key_Control:
            print("Ctrl released")

            self.ctrl_pressed = False
        # 确保其他按键事件能正常处理
        super(KLineWidget, self).keyReleaseEvent(event)
    
    def on_scroll(self, event):
        # 检查是否按下了Ctrl键

        if self.ctrl_pressed:
            # 获取当前活动的子图
            ax = event.inaxes
            if ax is None or not self.current_axes:
                return
            
            # 获取当前的x和y轴限制
            xlim = ax.get_xlim()
            ylim = ax.get_ylim()
            
            # 计算缩放因子
            scale_factor = 1.1 if event.button == 'up' else 0.9
            
            # 计算鼠标在数据坐标中的位置
            xdata, ydata = ax.transData.inverted().transform([event.x, event.y])
            
            # 调整x轴限制（保持鼠标位置不变）
            new_xlim = [
                xdata - (xdata - xlim[0]) * scale_factor,
                xdata + (xlim[1] - xdata) * scale_factor
            ]
            
            # 调整y轴限制（保持鼠标位置不变）
            new_ylim = [
                ydata - (ydata - ylim[0]) * scale_factor,
                ydata + (ylim[1] - ydata) * scale_factor
            ]
            
            # 应用新的限制到所有子图，确保同步缩放
            for axes in self.current_axes:
                axes.set_xlim(new_xlim)
                # 只有K线图和成交量图分别设置y轴
                if axes == self.current_axes[0]:  # K线图
                    axes.set_ylim(new_ylim)
                # 成交量图保持原始缩放比例
            
            # 重绘画布
            self.canvas.draw_idle()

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
        self.selected_indicator = "MACD"  # 选中的技术指标，默认显示MACD
        self.selected_auxiliary = "无"  # 选中的辅助线，默认无辅助线
        
        # 连接鼠标和键盘事件，使用matplotlib的事件系统
        self.canvas.mpl_connect('scroll_event', self.on_scroll)
        self.canvas.mpl_connect('key_press_event', self.on_key_press_mpl)
        self.canvas.mpl_connect('key_release_event', self.on_key_release_mpl)
        
        # 设置画布可接收焦点，确保键盘事件能被捕获
        self.canvas.setFocusPolicy(Qt.StrongFocus)
        self.canvas.setFocus()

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
    
    # 计算简单移动平均线
    def calculate_sma(self, data, period):
        if len(data) < period:
            return []
        # 使用numpy计算SMA
        sma = np.zeros_like(data, dtype=float)
        for i in range(period-1, len(data)):
            sma[i] = np.mean(data[i-period+1:i+1])
        return sma
    
    # 计算布尔线(Bollinger Bands)
    def calculate_bollinger_bands(self, close_prices, period=20, num_std=2):
        if len(close_prices) < period:
            return None
        
        # 计算中轨（SMA）
        middle_band = self.calculate_sma(close_prices, period)
        
        # 计算标准差
        std_dev = np.zeros_like(close_prices, dtype=float)
        for i in range(period-1, len(close_prices)):
            std_dev[i] = np.std(close_prices[i-period+1:i+1])
        
        # 计算上轨和下轨
        upper_band = middle_band + (std_dev * num_std)
        lower_band = middle_band - (std_dev * num_std)
        
        start_idx = period - 1
        return {
            'middle': middle_band[start_idx:],
            'upper': upper_band[start_idx:],
            'lower': lower_band[start_idx:],
            'start_index': start_idx
        }
    
    # 计算包络线(Envelope)
    def calculate_envelope(self, close_prices, period=20, percent=5):
        if len(close_prices) < period:
            return None
        
        # 计算中轨（SMA）
        middle_band = self.calculate_sma(close_prices, period)
        
        # 计算上轨和下轨（基于百分比）
        upper_band = middle_band * (1 + percent / 100)
        lower_band = middle_band * (1 - percent / 100)
        
        start_idx = period - 1
        return {
            'middle': middle_band[start_idx:],
            'upper': upper_band[start_idx:],
            'lower': lower_band[start_idx:],
            'start_index': start_idx
        }
    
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
    
    # 计算KDJ指标
    def calculate_kdj(self, data, n=9, m1=3, m2=3):
        if len(data) < n:
            return None
        
        high_prices = data['最高'].values
        low_prices = data['最低'].values
        close_prices = data['收盘'].values
        
        # 计算RSV值
        rsv = np.zeros_like(close_prices, dtype=float)
        for i in range(n-1, len(close_prices)):
            highest_high = np.max(high_prices[i-n+1:i+1])
            lowest_low = np.min(low_prices[i-n+1:i+1])
            if highest_high != lowest_low:
                rsv[i] = (close_prices[i] - lowest_low) / (highest_high - lowest_low) * 100
        
        # 计算K、D、J值
        k = np.zeros_like(rsv, dtype=float)
        d = np.zeros_like(rsv, dtype=float)
        j = np.zeros_like(rsv, dtype=float)
        
        # 初始值
        k[n-1] = 50
        d[n-1] = 50
        
        # 递推计算
        for i in range(n, len(rsv)):
            k[i] = (2/3) * k[i-1] + (1/3) * rsv[i]
            d[i] = (2/3) * d[i-1] + (1/3) * k[i]
            j[i] = 3 * k[i] - 2 * d[i]
        
        start_idx = n
        return {
            'k': k[start_idx:],
            'd': d[start_idx:],
            'j': j[start_idx:],
            'start_index': start_idx
        }
    
    # 计算RSI指标
    def calculate_rsi(self, close_prices, period=14):
        """
        计算相对强弱指标(RSI)
        实现使用Wilder平滑方法，这是技术分析中RSI的标准计算方式
        
        参数:
            close_prices: numpy数组或列表，包含收盘价数据
            period: 计算周期，默认14
            
        返回:
            包含RSI数据和起始索引的字典
        """

        # 确保输入是numpy数组
        data = np.array(close_prices, dtype=float)
        
        # 检查数据长度是否足够
        if len(data) <= period:
            return {'rsi': np.array([]), 'start_index': 0}
        
        # 计算价格变化（当前价格 - 前一天价格）
        delta = np.diff(data)
        
        # 分离涨跌 - 使用numpy where函数安全地创建涨跌数组
        gain = np.where(delta > 0, delta, 0)
        loss = np.where(delta < 0, -delta, 0)
        
        # 计算平均涨幅和平均跌幅（使用平滑移动平均方法）
        avg_gain = np.zeros_like(gain, dtype=float)
        avg_loss = np.zeros_like(loss, dtype=float)
        
        # 初始化第一个周期的简单平均值
        avg_gain[period-1] = np.mean(gain[:period])
        avg_loss[period-1] = np.mean(loss[:period])
        
        # 计算剩余的平滑移动平均值
        # 使用Wilder公式：avg = ((prev_avg * (period-1)) + current_value) / period
        for i in range(period, len(gain)):
            avg_gain[i] = ((avg_gain[i-1] * (period-1)) + gain[i]) / period
            avg_loss[i] = ((avg_loss[i-1] * (period-1)) + loss[i]) / period
        
        # 只处理有效的RSI值（从period位置开始）
        valid_gain = avg_gain[period-1:]
        valid_loss = avg_loss[period-1:]
        
        # 计算相对强度(RS)，避免除以零
        rs = np.zeros_like(valid_gain)
        
        # 对于有效的数据点，单独处理每个位置
        for i in range(len(valid_gain)):
            if valid_loss[i] == 0:
                # 如果平均跌幅为0，表示连续上涨，RS接近无穷大
                rs[i] = 100  # 设置为大值，使RSI接近100
            else:
                rs[i] = valid_gain[i] / valid_loss[i]
        
        # 计算RSI值
        rsi = 100 - (100 / (1 + rs))
        
        # 返回标准化的结果，start_index表示第一个有效RSI值对应的原始数据索引
        return {
            'rsi': rsi,
            'start_index': period  # RSI从period位置开始有效
        }
    
    # 设置K线数据并计算MACD
    def set_kline_data(self, kline_data):
        self.kline_data = kline_data
        # 假设close_prices是从kline_data中提取的收盘价列表
        close_prices = [item['close'] for item in kline_data]
        self.macd_data = self.calculate_macd(close_prices)
        self.update()  # 触发重绘

    def set_indicator(self, indicator):
        self.selected_indicator = indicator
        if self.current_data is not None:
            self.update_kline(self.current_data)
    
    def set_auxiliary(self, auxiliary):
        self.selected_auxiliary = auxiliary
        if self.current_data is not None:
            self.update_kline(self.current_data)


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
            
            # 根据选中的指标创建不同的子图布局
            if self.selected_indicator == "无":
                # 创建两个子图，一个用于K线，一个用于成交量
                ax1 = self.canvas.figure.add_axes([0.1, 0.3, 0.85, 0.6])  # K线图区域
                ax2 = self.canvas.figure.add_axes([0.1, 0.1, 0.85, 0.2])  # 成交量区域
                
                self.current_axes = [ax1, ax2]  # 保存axes引用用于同步缩放

                # 使用mplfinance绘制K线图，但不指定volume参数，后续单独绘制成交量
                mpf.plot(ohlc, type='candle', style='yahoo', ax=ax1, volume=False, 
                         datetime_format='%Y-%m-%d', 
                         show_nontrading=False)
                
                # 绘制选中的辅助线
                if self.selected_auxiliary != "无":
                    close_prices = data['收盘'].values
                    
                    if self.selected_auxiliary == "布尔线":
                        # 计算并绘制布尔线
                        bb_result = self.calculate_bollinger_bands(close_prices)
                        if bb_result:
                            middle = bb_result['middle']
                            upper = bb_result['upper']
                            lower = bb_result['lower']
                            start_idx = bb_result['start_index']
                            
                            # 使用与K线图相同的索引系统
                            dates = ohlc.index[start_idx:]
                            
                            # 确保数据长度一致
                            min_length = min(len(dates), len(middle), len(upper), len(lower))
                            if min_length > 0:
                                # 获取绘图的x轴位置（从0开始的整数索引）
                                x_positions = range(start_idx, start_idx + min_length)
                                
                                # 绘制布尔线
                                ax1.plot(x_positions, middle[:min_length], label='中轨', color='blue', linewidth=1.0)
                                ax1.plot(x_positions, upper[:min_length], label='上轨', color='gray', linestyle='--', linewidth=1.0)
                                ax1.plot(x_positions, lower[:min_length], label='下轨', color='gray', linestyle='--', linewidth=1.0)
                                ax1.legend(loc='upper left')
                    
                    elif self.selected_auxiliary == "包络线":
                        # 计算并绘制包络线
                        envelope_result = self.calculate_envelope(close_prices)
                        if envelope_result:
                            middle = envelope_result['middle']
                            upper = envelope_result['upper']
                            lower = envelope_result['lower']
                            start_idx = envelope_result['start_index']
                            
                            # 使用与K线图相同的索引系统
                            dates = ohlc.index[start_idx:]
                            
                            # 确保数据长度一致
                            min_length = min(len(dates), len(middle), len(upper), len(lower))
                            if min_length > 0:
                                # 获取绘图的x轴位置（从0开始的整数索引）
                                x_positions = range(start_idx, start_idx + min_length)
                                
                                # 绘制包络线
                                ax1.plot(x_positions, middle[:min_length], label='中轨', color='green', linewidth=1.0)
                                ax1.plot(x_positions, upper[:min_length], label='上轨', color='gray', linestyle='--', linewidth=1.0)
                                ax1.plot(x_positions, lower[:min_length], label='下轨', color='gray', linestyle='--', linewidth=1.0)
                                ax1.legend(loc='upper left')
                
                # 单独绘制成交量
                ax2.bar(ohlc.index, ohlc['Volume'], color=['red' if close > open else 'green' 
                         for close, open in zip(ohlc['Close'], ohlc['Open'])], alpha=0.6)
                ax2.set_ylabel('成交量')
                
                # 隐藏K线图的x轴标签，避免与成交量图重叠
                for tick in ax1.get_xticklabels():
                    tick.set_visible(False)
            else:
                # 创建三个子图，用于K线、成交量和技术指标
                ax1 = self.canvas.figure.add_axes([0.1, 0.4, 0.85, 0.5])  # K线图区域
                ax2 = self.canvas.figure.add_axes([0.1, 0.2, 0.85, 0.15])  # 成交量区域
                ax3 = self.canvas.figure.add_axes([0.1, 0.05, 0.85, 0.15])  # 技术指标区域
                
                self.current_axes = [ax1, ax2, ax3]  # 保存axes引用用于同步缩放
                
                # 使用mplfinance绘制K线图，但不指定volume参数，后续单独绘制成交量
                mpf.plot(ohlc, type='candle', ax=ax1, volume=False, 
                         datetime_format='%Y-%m-%d', 
                         show_nontrading=False)
                
                # 单独绘制成交量
                ax2.bar(ohlc.index, ohlc['Volume'], color=['red' if close > open else 'green' 
                         for close, open in zip(ohlc['Close'], ohlc['Open'])], alpha=0.6)
                ax2.set_ylabel('成交量')
                
                # 隐藏K线图的x轴标签，避免与其他子图重叠
                for tick in ax1.get_xticklabels():
                    tick.set_visible(False)
                
                # 根据选中的指标绘制相应的图表
                if self.selected_indicator == "MACD":
                    # 计算并绘制MACD
                    close_prices = data['收盘'].values
                    macd_result = self.calculate_macd(close_prices)
                    if macd_result:
                        # 获取MACD数据
                        dif = macd_result['dif']
                        dea = macd_result['dea']
                        hist = macd_result['hist']
                        start_idx = macd_result['start_index']
                        
                        # 获取对应的日期索引
                        dates = data.index[start_idx:]
                        
                        # 确保数据长度一致
                        min_length = min(len(dates), len(dif), len(dea), len(hist))
                        if min_length > 0:
                            # 裁剪所有数据到最小长度
                            dates_trimmed = dates[:min_length]
                            dif_trimmed = dif[:min_length]
                            dea_trimmed = dea[:min_length]
                            hist_trimmed = hist[:min_length]
                            
                            # 绘制DIF和DEA线
                            ax3.plot(dates_trimmed, dif_trimmed, label='DIF', color='blue', linewidth=1.5)
                            ax3.plot(dates_trimmed, dea_trimmed, label='DEA', color='orange', linewidth=1.5)
                            
                            # 绘制MACD柱状图
                            colors = ['red' if h > 0 else 'green' for h in hist_trimmed]
                            ax3.bar(dates_trimmed, hist_trimmed, color=colors, alpha=0.7)
                            
                            # 设置MACD图的标题和图例
                            ax3.set_title('MACD')
                            ax3.legend()
                
                elif self.selected_indicator == "KDJ":
                    # 计算并绘制KDJ
                    kdj_result = self.calculate_kdj(data)
                    if kdj_result:
                        # 获取KDJ数据
                        k = kdj_result['k']
                        d = kdj_result['d']
                        j = kdj_result['j']
                        start_idx = kdj_result['start_index']
                        
                        # 获取对应的日期索引
                        dates = data.index[start_idx:]
                        
                        # 确保数据长度一致
                        min_length = min(len(dates), len(k), len(d), len(j))
                        if min_length > 0:
                            # 裁剪所有数据到最小长度
                            dates_trimmed = dates[:min_length]
                            k_trimmed = k[:min_length]
                            d_trimmed = d[:min_length]
                            j_trimmed = j[:min_length]
                            
                            # 绘制K、D、J线
                            ax3.plot(dates_trimmed, k_trimmed, label='K', color='blue', linewidth=1.5)
                            ax3.plot(dates_trimmed, d_trimmed, label='D', color='orange', linewidth=1.5)
                            ax3.plot(dates_trimmed, j_trimmed, label='J', color='green', linewidth=1.5)
                            
                            # 添加超买超卖线
                            ax3.axhline(y=80, color='gray', linestyle='--', alpha=0.5)
                            ax3.axhline(y=20, color='gray', linestyle='--', alpha=0.5)
                            
                            # 设置KDJ图的标题和图例
                            ax3.set_title('KDJ')
                            ax3.legend()
                
                elif self.selected_indicator == "RSI":
                    # 计算并绘制RSI
                    close_prices = data['收盘'].values
                    rsi_result = self.calculate_rsi(close_prices)
                    if rsi_result:
                        # 获取RSI数据
                        rsi = rsi_result['rsi']
                        start_idx = rsi_result['start_index']
                        
                        # 获取对应的日期索引
                        dates = data.index[start_idx:]
                        
                        # 确保数据长度一致
                        min_length = min(len(dates), len(rsi))
                        if min_length > 0:
                            # 裁剪所有数据到最小长度
                            dates_trimmed = dates[:min_length]
                            rsi_trimmed = rsi[:min_length]
                            
                            # 绘制RSI线
                            ax3.plot(dates_trimmed, rsi_trimmed, label='RSI', color='purple', linewidth=1.5)
                            
                            # 添加超买超卖线
                            ax3.axhline(y=70, color='gray', linestyle='--', alpha=0.5)
                            ax3.axhline(y=30, color='gray', linestyle='--', alpha=0.5)
                            
                            # 设置RSI图的标题和图例
                            ax3.set_title('RSI')
                            ax3.legend()
                
                # 格式化x轴日期标签
                self.canvas.figure.autofmt_xdate()
            
            # 为K线图添加标题和标签
            if len(self.current_axes) > 0:
                self.current_axes[0].set_title('K线图')
                self.current_axes[0].set_ylabel('价格')
                
                # 如果有成交量图，确保设置适当的标签
                if len(self.current_axes) > 1:
                    self.current_axes[1].set_ylabel('成交量')
                
                # 如果有MACD图，确保设置适当的标签
                if len(self.current_axes) > 2:
                    self.current_axes[2].set_ylabel('MACD')
                    
            # 格式化日期标签显示
            self.canvas.figure.autofmt_xdate()
            
            # 启用鼠标交互功能
            self.canvas.figure.subplots_adjust(bottom=0.2)

            # 为子图添加事件处理，确保联动缩放
            for ax in self.current_axes:
                ax.set_navigate(True)
                ax.set_navigate_mode('PAN')
        else:
            ax = self.canvas.figure.add_subplot(111)
            ax.text(0.5, 0.5, '暂无数据', ha='center', va='center', transform=ax.transAxes)
        
        # 避免使用tight_layout()，因为它与add_axes()创建的子图布局不完全兼容
        # 使用subplots_adjust替代，手动控制子图间距
        self.canvas.figure.subplots_adjust(left=0.1, right=0.9, top=0.9, bottom=0.1)
        self.canvas.draw()

    # 使用matplotlib的键盘事件处理
    def on_key_press_mpl(self, event):
        # print(f"Matplotlib key pressed: {event.key}")
        if event.key == 'control' or event.key == 'ctrl':
            # print("Ctrl pressed (matplotlib)")
            self.ctrl_pressed = True
            
    def on_key_release_mpl(self, event):
        # print(f"Matplotlib key released: {event.key}")
        if event.key == 'control' or event.key == 'ctrl':
            # print("Ctrl released (matplotlib)")
            self.ctrl_pressed = False
            
    # 保留Qt的键盘事件处理作为备份
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Control:
            self.ctrl_pressed = True
        super(KLineWidget, self).keyPressEvent(event)
    
    def keyReleaseEvent(self, event):
        if event.key() == Qt.Key_Control:
            self.ctrl_pressed = False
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
            print("当前子图xlim, ylim:", xlim, ylim)
            
            # 计算缩放因子
            scale_factor = 1.1 if event.button == 'down' else 0.9
            
            # 计算鼠标在数据坐标中的位置
            xdata, ydata = ax.transData.inverted().transform([event.x, event.y])
            
            # 调整x轴限制（保持鼠标位置不变）
            new_xlim = [
                xdata - (xdata - xlim[0]) * scale_factor,
                xdata + (xlim[1] - xdata) * scale_factor
            ]

            print(new_xlim)
            
            # 调整y轴限制（保持鼠标位置不变）
            new_ylim = [
                ydata - (ydata - ylim[0]) * scale_factor,
                ydata + (ylim[1] - ydata) * scale_factor
            ]
            
            # 应用新的限制到所有子图，确保同步缩放
            for axes in self.current_axes:
                xlim = axes.get_xlim()
                ylim = axes.get_ylim()
                print(xlim, ylim)
                # 所有子图同步x轴缩放
                axes.set_xlim(new_xlim)
                
                # 所有子图也同步y轴缩放
                # 计算每个子图的对应y轴缩放，基于相同的缩放因子但保持各自的鼠标位置
                axes_ylim = axes.get_ylim()
                
                # 计算鼠标在当前子图中的y坐标位置（比例）
                try:
                    # 如果鼠标位置在子图内，使用实际鼠标位置
                    axes_ydata = axes.transData.inverted().transform([event.x, event.y])[1]
                    axes_new_ylim = [
                        axes_ydata - (axes_ydata - axes_ylim[0]) * scale_factor,
                        axes_ydata + (axes_ylim[1] - axes_ydata) * scale_factor
                    ]
                except:
                    # 如果无法获取鼠标在子图中的位置，则使用子图中心作为参考点
                    center = (axes_ylim[0] + axes_ylim[1]) / 2
                    range_half = (axes_ylim[1] - axes_ylim[0]) / 2
                    axes_new_ylim = [
                        center - range_half * scale_factor,
                        center + range_half * scale_factor
                    ]
                
                axes.set_ylim(axes_new_ylim)
            
            # 重绘画布
            self.canvas.draw_idle()

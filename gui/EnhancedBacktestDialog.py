from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QListWidget, QLabel, QDialog, QFormLayout,
    QDateEdit, QLineEdit, QDoubleSpinBox, QMessageBox, QComboBox,
    QGroupBox, QSpinBox, QCheckBox
)
from PyQt5.QtCore import QDate, Qt


class EnhancedBacktestDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("高级回测配置")
        self.resize(500, 500)

        # 主布局
        main_layout = QVBoxLayout(self)

        # 策略选择部分
        strategy_group = QGroupBox("策略配置")
        strategy_layout = QVBoxLayout(strategy_group)

        # 策略选择下拉框
        strategy_row = QHBoxLayout()
        strategy_label = QLabel("策略选择:")
        self.strategy_combo = QComboBox()
        self.strategy_combo.addItems(["MA趋势策略", "RSRS策略", "突破策略"])
        self.strategy_combo.currentIndexChanged.connect(self.on_strategy_changed)
        strategy_row.addWidget(strategy_label)
        strategy_row.addWidget(self.strategy_combo)
        strategy_row.addStretch()
        strategy_layout.addLayout(strategy_row)

        # 动态参数区域
        self.param_widget = QWidget()
        self.param_layout = QFormLayout(self.param_widget)
        strategy_layout.addWidget(self.param_widget)

        main_layout.addWidget(strategy_group)

        # 基本参数部分
        basic_group = QGroupBox("基本参数")
        basic_layout = QFormLayout(basic_group)

        # 开始时间
        self.start_date_edit = QDateEdit(QDate.currentDate().addYears(-2))
        self.start_date_edit.setCalendarPopup(True)
        basic_layout.addRow("开始时间:", self.start_date_edit)

        # 结束时间
        self.end_date_edit = QDateEdit(QDate.currentDate().addYears(-1))
        self.end_date_edit.setCalendarPopup(True)
        basic_layout.addRow("结束时间:", self.end_date_edit)

        # 股票代码
        self.symbol_edit = QLineEdit()
        self.symbol_edit.setPlaceholderText("例如: 000001 (可选，留空使用当前搜索的股票)")
        basic_layout.addRow("股票代码:", self.symbol_edit)

        # 起始资金
        self.capital_edit = QDoubleSpinBox()
        self.capital_edit.setRange(1000, 1000000000)
        self.capital_edit.setValue(100000)
        self.capital_edit.setSingleStep(10000)
        self.capital_edit.setPrefix("¥ ")
        basic_layout.addRow("起始资金:", self.capital_edit)

        main_layout.addWidget(basic_group)

        # 输出选项部分
        output_group = QGroupBox("输出选项")
        output_layout = QVBoxLayout(output_group)

        self.show_signal_check = QCheckBox("显示交易信号图")
        self.show_signal_check.setChecked(True)
        output_layout.addWidget(self.show_signal_check)

        self.generate_report_check = QCheckBox("生成回测报告")
        self.generate_report_check.setChecked(False)
        output_layout.addWidget(self.generate_report_check)

        main_layout.addWidget(output_group)

        # 按钮部分
        button_layout = QHBoxLayout()
        self.backtest_button = QPushButton("开始回测")
        self.cancel_button = QPushButton("取消")
        button_layout.addStretch()
        button_layout.addWidget(self.backtest_button)
        button_layout.addWidget(self.cancel_button)
        main_layout.addLayout(button_layout)

        # 连接信号
        self.backtest_button.clicked.connect(self.accept)
        self.cancel_button.clicked.connect(self.reject)

        # 初始化策略参数
        self.init_strategy_params()
        self.on_strategy_changed(0)  # 初始化显示第一个策略的参数

    def init_strategy_params(self):
        """初始化策略参数控件"""
        self.param_widgets = {}

        # MA趋势策略参数
        ma_params = {}
        ma_params['ma_short'] = QSpinBox()
        ma_params['ma_short'].setRange(5, 60)
        ma_params['ma_short'].setValue(5)
        ma_params['ma_short'].setSuffix("日")

        ma_params['ma_long'] = QSpinBox()
        ma_params['ma_long'].setRange(10, 250)
        ma_params['ma_long'].setValue(20)
        ma_params['ma_long'].setSuffix("日")

        ma_params['threshold_build'] = QDoubleSpinBox()
        ma_params['threshold_build'].setRange(0.0, 0.1)
        ma_params['threshold_build'].setValue(0.001)
        ma_params['threshold_build'].setSingleStep(0.0005)
        ma_params['threshold_build'].setDecimals(4)

        ma_params['threshold_hold'] = QDoubleSpinBox()
        ma_params['threshold_hold'].setRange(0.0, 0.1)
        ma_params['threshold_hold'].setValue(0.00315)
        ma_params['threshold_hold'].setSingleStep(0.0005)
        ma_params['threshold_hold'].setDecimals(4)

        self.param_widgets["MA趋势策略"] = ma_params

        # RSRS策略参数
        rsrs_params = {}
        rsrs_params['window_size'] = QSpinBox()
        rsrs_params['window_size'].setRange(5, 60)
        rsrs_params['window_size'].setValue(18)
        rsrs_params['window_size'].setSuffix("日")

        rsrs_params['buy_threshold'] = QDoubleSpinBox()
        rsrs_params['buy_threshold'].setRange(0.5, 2.0)
        rsrs_params['buy_threshold'].setValue(1.0)
        rsrs_params['buy_threshold'].setSingleStep(0.1)
        rsrs_params['buy_threshold'].setDecimals(2)

        rsrs_params['sell_threshold'] = QDoubleSpinBox()
        rsrs_params['sell_threshold'].setRange(0.0, 1.5)
        rsrs_params['sell_threshold'].setValue(0.8)
        rsrs_params['sell_threshold'].setSingleStep(0.1)
        rsrs_params['sell_threshold'].setDecimals(2)

        self.param_widgets["RSRS策略"] = rsrs_params

        # 突破策略参数
        breakthrough_params = {}
        breakthrough_params['ma_short'] = QSpinBox()
        breakthrough_params['ma_short'].setRange(5, 60)
        breakthrough_params['ma_short'].setValue(20)
        breakthrough_params['ma_short'].setSuffix("日")

        breakthrough_params['ma_long'] = QSpinBox()
        breakthrough_params['ma_long'].setRange(20, 250)
        breakthrough_params['ma_long'].setValue(60)
        breakthrough_params['ma_long'].setSuffix("日")

        self.param_widgets["突破策略"] = breakthrough_params

    def on_strategy_changed(self, index):
        """策略选择变化时的回调函数"""
        # 清除现有参数控件
        while self.param_layout.rowCount() > 0:
            self.param_layout.removeRow(0)

        strategy_name = self.strategy_combo.currentText()

        if strategy_name in self.param_widgets:
            params = self.param_widgets[strategy_name]

            # 根据策略类型添加参数控件
            if strategy_name == "MA趋势策略":
                self.param_layout.addRow("短期均线周期:", params['ma_short'])
                self.param_layout.addRow("长期均线周期:", params['ma_long'])
                self.param_layout.addRow("建仓阈值:", params['threshold_build'])
                self.param_layout.addRow("持仓阈值:", params['threshold_hold'])

            elif strategy_name == "RSRS策略":
                self.param_layout.addRow("计算窗口大小:", params['window_size'])
                self.param_layout.addRow("买入阈值:", params['buy_threshold'])
                self.param_layout.addRow("卖出阈值:", params['sell_threshold'])

            elif strategy_name == "突破策略":
                self.param_layout.addRow("短期均线周期:", params['ma_short'])
                self.param_layout.addRow("长期均线周期:", params['ma_long'])

        # 更新对话框大小
        self.adjustSize()

    def get_config(self):
        """获取完整的配置字典"""
        strategy_name = self.strategy_combo.currentText()
        params = {}

        if strategy_name in self.param_widgets:
            param_widgets = self.param_widgets[strategy_name]
            for param_name, widget in param_widgets.items():
                if isinstance(widget, QSpinBox):
                    params[param_name] = widget.value()
                elif isinstance(widget, QDoubleSpinBox):
                    params[param_name] = widget.value()
                elif isinstance(widget, QLineEdit):
                    params[param_name] = widget.text()

        config = {
            'strategy': strategy_name,
            'params': params,
            'start_date': self.start_date_edit.date().toString("yyyyMMdd"),
            'end_date': self.end_date_edit.date().toString("yyyyMMdd"),
            'symbol': self.symbol_edit.text().strip(),
            'capital': self.capital_edit.value(),
            'show_signal': self.show_signal_check.isChecked(),
            'generate_report': self.generate_report_check.isChecked()
        }

        return config

    def validate_config(self):
        """验证配置是否有效"""
        symbol = self.symbol_edit.text().strip()
        if not symbol:
            QMessageBox.warning(self, "警告", "请输入股票代码")
            return False

        start_date = self.start_date_edit.date()
        end_date = self.end_date_edit.date()
        if start_date > end_date:
            QMessageBox.warning(self, "警告", "开始时间不能晚于结束时间")
            return False

        capital = self.capital_edit.value()
        if capital <= 0:
            QMessageBox.warning(self, "警告", "起始资金必须大于0")
            return False

        return True
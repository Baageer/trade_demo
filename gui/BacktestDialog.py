from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QPushButton, QListWidget, QLabel, QDialog, QFormLayout, 
    QDateEdit, QLineEdit, QDoubleSpinBox, QMessageBox
)
from PyQt5.QtCore import QDate, Qt

class BacktestDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("回测条件")
        self.resize(300, 200)
        
        layout = QFormLayout(self)
        
        # 开始时间
        self.start_date_edit = QDateEdit(QDate.currentDate().addYears(-1))
        self.start_date_edit.setCalendarPopup(True)
        layout.addRow("开始时间:", self.start_date_edit)
        
        # 结束时间
        self.end_date_edit = QDateEdit(QDate.currentDate())
        self.end_date_edit.setCalendarPopup(True)
        layout.addRow("结束时间:", self.end_date_edit)
        
        # 起始资金
        self.capital_edit = QDoubleSpinBox()
        self.capital_edit.setRange(1000, 100000000)
        self.capital_edit.setValue(100000)
        self.capital_edit.setSingleStep(10000)
        layout.addRow("起始资金:", self.capital_edit)
        
        # 按钮
        button_layout = QHBoxLayout()
        self.backtest_button = QPushButton("开始回测")
        self.cancel_button = QPushButton("取消")
        button_layout.addWidget(self.backtest_button)
        button_layout.addWidget(self.cancel_button)
        layout.addRow(button_layout)
        
        # 连接信号
        self.backtest_button.clicked.connect(self.accept)
        self.cancel_button.clicked.connect(self.reject)
    
    def get_data(self):
        start_date = self.start_date_edit.date().toString("yyyyMMdd")
        end_date = self.end_date_edit.date().toString("yyyyMMdd")
        capital = self.capital_edit.value()
        return start_date, end_date, capital

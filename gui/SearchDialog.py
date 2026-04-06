from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QPushButton, QListWidget, QLabel, QDialog, QFormLayout, 
    QDateEdit, QLineEdit, QDoubleSpinBox, QMessageBox
)
from PyQt5.QtCore import QDate, Qt

class SearchDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("搜索条件")
        self.resize(300, 200)
        
        layout = QFormLayout(self)
        
        # 开始时间
        self.start_date_edit = QDateEdit(QDate.currentDate().addYears(-2))
        self.start_date_edit.setCalendarPopup(True)
        layout.addRow("开始时间:", self.start_date_edit)
        
        # 结束时间
        self.end_date_edit = QDateEdit(QDate.currentDate().addYears(-1))
        self.end_date_edit.setCalendarPopup(True)
        layout.addRow("结束时间:", self.end_date_edit)
        
        # 标的代码
        self.symbol_edit = QLineEdit()
        self.symbol_edit.setPlaceholderText("例如: 000001")
        self.symbol_edit.setText("000001")  ## test code
        layout.addRow("标的代码:", self.symbol_edit)
        
        # 按钮
        button_layout = QHBoxLayout()
        self.search_button = QPushButton("开始搜索")
        self.cancel_button = QPushButton("取消")
        button_layout.addWidget(self.search_button)
        button_layout.addWidget(self.cancel_button)
        layout.addRow(button_layout)
        
        # 连接信号
        self.search_button.clicked.connect(self.accept)
        self.cancel_button.clicked.connect(self.reject)
    
    def get_data(self):
        start_date = self.start_date_edit.date().toString("yyyyMMdd")
        end_date = self.end_date_edit.date().toString("yyyyMMdd")
        symbol = self.symbol_edit.text().strip()
        return start_date, end_date, symbol
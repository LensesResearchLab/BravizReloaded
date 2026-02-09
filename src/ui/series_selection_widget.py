from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem, 
                             QPushButton, QHeaderView, QLabel, QMessageBox)
from PyQt6.QtCore import Qt, pyqtSignal

class SeriesSelectionWidget(QWidget):
    series_selected = pyqtSignal(str, str) # uid, description
    back_clicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.series_list = []
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # Header Layout
        header_layout = QHBoxLayout()
        
        btn_back = QPushButton("Back")
        btn_back.clicked.connect(self.back_clicked.emit)
        header_layout.addWidget(btn_back)
        
        self.lbl_title = QLabel("Select Series")
        self.lbl_title.setStyleSheet("font-size: 18px; font-weight: bold;")
        self.lbl_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header_layout.addWidget(self.lbl_title)
        
        header_layout.addStretch() # Balance the back button if needed, or just keep it simple
        
        layout.addLayout(header_layout)
        
        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["Modality", "Description", "Instances", "Size", "UID"])
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.doubleClicked.connect(self.confirm_selection)
        layout.addWidget(self.table)
        
        # Load Button
        btn_select = QPushButton("Load Series")
        btn_select.clicked.connect(self.confirm_selection)
        btn_select.setStyleSheet("padding: 10px; background-color: #007AFF; color: white; font-weight: bold;")
        layout.addWidget(btn_select)

    def set_data(self, patient_id, series_list):
        self.lbl_title.setText(f"Select Series for {patient_id}")
        self.series_list = series_list
        self.populate_table()

    def populate_table(self):
        self.table.setRowCount(0) # Clear
        self.table.setRowCount(len(self.series_list))
        for i, series in enumerate(self.series_list):
            self.table.setItem(i, 0, QTableWidgetItem(series.get('modality', 'Unknown')))
            self.table.setItem(i, 1, QTableWidgetItem(series.get('description', 'No Description')))
            self.table.setItem(i, 2, QTableWidgetItem(str(series.get('instances', 0))))
            self.table.setItem(i, 3, QTableWidgetItem(series.get('size', 'Unknown')))
            self.table.setItem(i, 4, QTableWidgetItem(series.get('uid', '')))
            
    def confirm_selection(self):
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Selection Required", "Please select a series from the list.")
            return
            
        selected_uid = self.table.item(row, 4).text()
        # Get description for display
        desc = self.table.item(row, 1).text()
        modality = self.table.item(row, 0).text()
        full_desc = f"{modality} - {desc}"
        
        self.series_selected.emit(selected_uid, full_desc)


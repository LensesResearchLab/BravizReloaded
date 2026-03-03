# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'E:\braviz\braviz\interaction\qt_guis\import_from_excel.ui'
#
# Created by: PyQt5 (migrado desde PyQt4) 4.11.4
#
# WARNING! All changes made in this file will be lost!

from PyQt5 import QtCore, QtGui, QtWidgets

_translate = QtCore.QCoreApplication.translate
class Ui_import_from_excel(object):
    def setupUi(self, import_from_excel):
        import_from_excel.setObjectName("import_from_excel")
        import_from_excel.resize(926, 705)
        self.verticalLayout = QtWidgets.QVBoxLayout(import_from_excel)
        self.verticalLayout.setObjectName("verticalLayout")
        self.frame = QtWidgets.QFrame(import_from_excel)
        self.frame.setObjectName("frame")
        self.gridLayout_2 = QtWidgets.QGridLayout(self.frame)
        self.gridLayout_2.setContentsMargins(0, 0, 0, 0)
        self.gridLayout_2.setObjectName("gridLayout_2")
        self.select_file_button = QtWidgets.QPushButton(self.frame)
        self.select_file_button.setObjectName("select_file_button")
        self.gridLayout_2.addWidget(self.select_file_button, 0, 0, 1, 1)
        self.file_name_label = QtWidgets.QLineEdit(self.frame)
        self.file_name_label.setReadOnly(True)
        self.file_name_label.setObjectName("file_name_label")
        self.gridLayout_2.addWidget(self.file_name_label, 0, 1, 1, 1)
        self.omitExistent = QtWidgets.QCheckBox(self.frame)
        self.omitExistent.setObjectName("omitExistent")
        self.gridLayout_2.addWidget(self.omitExistent, 1, 0, 1, 1)
        self.verticalLayout.addWidget(self.frame)
        self.label = QtWidgets.QLabel(import_from_excel)
        self.label.setObjectName("label")
        self.verticalLayout.addWidget(self.label)
        self.tableView = QtWidgets.QTableView(import_from_excel)
        self.tableView.setAlternatingRowColors(True)
        self.tableView.setObjectName("tableView")
        self.verticalLayout.addWidget(self.tableView)
        self.frame_2 = QtWidgets.QFrame(import_from_excel)
        self.frame_2.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.frame_2.setFrameShadow(QtWidgets.QFrame.Plain)
        self.frame_2.setObjectName("frame_2")
        self.horizontalLayout = QtWidgets.QHBoxLayout(self.frame_2)
        self.horizontalLayout.setContentsMargins(0, 0, 0, 0)
        self.horizontalLayout.setObjectName("horizontalLayout")
        self.progressBar = QtWidgets.QProgressBar(self.frame_2)
        self.progressBar.setProperty("value", 24)
        self.progressBar.setObjectName("progressBar")
        self.horizontalLayout.addWidget(self.progressBar)
        self.buttonBox = QtWidgets.QDialogButtonBox(self.frame_2)
        self.buttonBox.setStandardButtons(QtWidgets.QDialogButtonBox.Close|QtWidgets.QDialogButtonBox.Save)
        self.buttonBox.setObjectName("buttonBox")
        self.horizontalLayout.addWidget(self.buttonBox)
        self.verticalLayout.addWidget(self.frame_2)

        self.retranslateUi(import_from_excel)
        QtCore.QMetaObject.connectSlotsByName(import_from_excel)

    def retranslateUi(self, import_from_excel):
        import_from_excel.setWindowTitle(_translate("import_from_excel", "Import from excel", None))
        self.select_file_button.setText(_translate("import_from_excel", "Select File", None))
        self.omitExistent.setToolTip(_translate("import_from_excel", "Omit variables whose name appears already in the database", None))
        self.omitExistent.setText(_translate("import_from_excel", "Omit existent", None))
        self.label.setText(_translate("import_from_excel", "Preview:", None))


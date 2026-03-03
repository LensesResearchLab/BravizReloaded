# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'E:\braviz\braviz\interaction\qt_guis\load_roi.ui'
#
# Created by: PyQt5 (migrado desde PyQt4) 4.11.4
#
# WARNING! All changes made in this file will be lost!

from PyQt5 import QtCore, QtGui, QtWidgets

_translate = QtCore.QCoreApplication.translate
class Ui_LoadRoiDialog(object):
    def setupUi(self, LoadRoiDialog):
        LoadRoiDialog.setObjectName("LoadRoiDialog")
        LoadRoiDialog.setWindowModality(QtCore.Qt.ApplicationModal)
        LoadRoiDialog.resize(400, 300)
        LoadRoiDialog.setSizeGripEnabled(True)
        LoadRoiDialog.setModal(True)
        self.verticalLayout = QtWidgets.QVBoxLayout(LoadRoiDialog)
        self.verticalLayout.setObjectName("verticalLayout")
        self.tableView = QtWidgets.QTableView(LoadRoiDialog)
        self.tableView.setAlternatingRowColors(True)
        self.tableView.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        self.tableView.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.tableView.setObjectName("tableView")
        self.tableView.horizontalHeader().setStretchLastSection(True)
        self.tableView.verticalHeader().setVisible(False)
        self.verticalLayout.addWidget(self.tableView)
        self.buttonBox = QtWidgets.QDialogButtonBox(LoadRoiDialog)
        self.buttonBox.setOrientation(QtCore.Qt.Horizontal)
        self.buttonBox.setStandardButtons(QtWidgets.QDialogButtonBox.Cancel|QtWidgets.QDialogButtonBox.Open)
        self.buttonBox.setObjectName("buttonBox")
        self.verticalLayout.addWidget(self.buttonBox)

        self.retranslateUi(LoadRoiDialog)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL("accepted()"), LoadRoiDialog.accept)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL("rejected()"), LoadRoiDialog.reject)
        QtCore.QMetaObject.connectSlotsByName(LoadRoiDialog)

    def retranslateUi(self, LoadRoiDialog):
        LoadRoiDialog.setWindowTitle(_translate("LoadRoiDialog", "Load ROI", None))


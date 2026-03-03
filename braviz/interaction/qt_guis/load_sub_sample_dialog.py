# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'E:\braviz\braviz\interaction\qt_guis\load_sub_sample_dialog.ui'
#
# Created by: PyQt5 (migrado desde PyQt4) 4.11.4
#
# WARNING! All changes made in this file will be lost!

from PyQt5 import QtCore, QtGui, QtWidgets

_translate = QtCore.QCoreApplication.translate
class Ui_LoadSampleDialog(object):
    def setupUi(self, LoadSampleDialog):
        LoadSampleDialog.setObjectName("LoadSampleDialog")
        LoadSampleDialog.setWindowModality(QtCore.Qt.ApplicationModal)
        LoadSampleDialog.resize(400, 300)
        self.verticalLayout = QtWidgets.QVBoxLayout(LoadSampleDialog)
        self.verticalLayout.setObjectName("verticalLayout")
        self.Layout = QtWidgets.QFrame(LoadSampleDialog)
        self.Layout.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.Layout.setFrameShadow(QtWidgets.QFrame.Raised)
        self.Layout.setObjectName("Layout")
        self.gridLayout = QtWidgets.QGridLayout(self.Layout)
        self.gridLayout.setObjectName("gridLayout")
        self.tableView = QtWidgets.QTableView(self.Layout)
        self.tableView.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.tableView.setAlternatingRowColors(True)
        self.tableView.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        self.tableView.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.tableView.setSortingEnabled(True)
        self.tableView.setObjectName("tableView")
        self.tableView.horizontalHeader().setStretchLastSection(True)
        self.tableView.verticalHeader().setVisible(False)
        self.gridLayout.addWidget(self.tableView, 0, 0, 1, 1)
        self.verticalLayout.addWidget(self.Layout)
        self.buttonBox = QtWidgets.QDialogButtonBox(LoadSampleDialog)
        self.buttonBox.setOrientation(QtCore.Qt.Horizontal)
        self.buttonBox.setStandardButtons(QtWidgets.QDialogButtonBox.Cancel|QtWidgets.QDialogButtonBox.Ok)
        self.buttonBox.setObjectName("buttonBox")
        self.verticalLayout.addWidget(self.buttonBox)

        self.retranslateUi(LoadSampleDialog)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL("accepted()"), LoadSampleDialog.accept)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL("rejected()"), LoadSampleDialog.reject)
        QtCore.QMetaObject.connectSlotsByName(LoadSampleDialog)

    def retranslateUi(self, LoadSampleDialog):
        LoadSampleDialog.setWindowTitle(_translate("LoadSampleDialog", "Select Sub Sample", None))


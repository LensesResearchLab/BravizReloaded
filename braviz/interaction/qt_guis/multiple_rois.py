# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'E:\braviz\braviz\interaction\qt_guis\multiple_rois.ui'
#
# Created by: PyQt5 (migrado desde PyQt4) 4.11.4
#
# WARNING! All changes made in this file will be lost!

from PyQt5 import QtCore, QtGui, QtWidgets

_translate = QtCore.QCoreApplication.translate
class Ui_MultipleRoisDialog(object):
    def setupUi(self, MultipleRoisDialog):
        MultipleRoisDialog.setObjectName("MultipleRoisDialog")
        MultipleRoisDialog.setWindowModality(QtCore.Qt.ApplicationModal)
        MultipleRoisDialog.resize(400, 300)
        MultipleRoisDialog.setSizeGripEnabled(True)
        MultipleRoisDialog.setModal(True)
        self.verticalLayout = QtWidgets.QVBoxLayout(MultipleRoisDialog)
        self.verticalLayout.setObjectName("verticalLayout")
        self.tableView = QtWidgets.QTableView(MultipleRoisDialog)
        self.tableView.setAlternatingRowColors(True)
        self.tableView.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        self.tableView.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.tableView.setObjectName("tableView")
        self.tableView.horizontalHeader().setStretchLastSection(True)
        self.tableView.verticalHeader().setVisible(False)
        self.verticalLayout.addWidget(self.tableView)
        self.buttonBox = QtWidgets.QDialogButtonBox(MultipleRoisDialog)
        self.buttonBox.setOrientation(QtCore.Qt.Horizontal)
        self.buttonBox.setStandardButtons(QtWidgets.QDialogButtonBox.Cancel|QtWidgets.QDialogButtonBox.Ok)
        self.buttonBox.setObjectName("buttonBox")
        self.verticalLayout.addWidget(self.buttonBox)

        self.retranslateUi(MultipleRoisDialog)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL("accepted()"), MultipleRoisDialog.accept)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL("rejected()"), MultipleRoisDialog.reject)
        QtCore.QMetaObject.connectSlotsByName(MultipleRoisDialog)

    def retranslateUi(self, MultipleRoisDialog):
        MultipleRoisDialog.setWindowTitle(_translate("MultipleRoisDialog", "Multiple Rois", None))


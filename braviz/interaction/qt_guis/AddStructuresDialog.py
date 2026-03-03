# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'E:\braviz\braviz\interaction\qt_guis\AddStructuresDialog.ui'
#
# Created by: PyQt5 (migrado desde PyQt4) 4.11.4
#
# WARNING! All changes made in this file will be lost!

from PyQt5 import QtCore, QtGui, QtWidgets

_translate = QtCore.QCoreApplication.translate
class Ui_AddSegmented(object):
    def setupUi(self, AddSegmented):
        AddSegmented.setObjectName("AddSegmented")
        AddSegmented.setWindowModality(QtCore.Qt.ApplicationModal)
        AddSegmented.resize(400, 300)
        AddSegmented.setSizeGripEnabled(True)
        AddSegmented.setModal(True)
        self.verticalLayout = QtWidgets.QVBoxLayout(AddSegmented)
        self.verticalLayout.setObjectName("verticalLayout")
        self.label = QtWidgets.QLabel(AddSegmented)
        self.label.setObjectName("label")
        self.verticalLayout.addWidget(self.label)
        self.treeView = QtWidgets.QTreeView(AddSegmented)
        self.treeView.setAlternatingRowColors(True)
        self.treeView.setObjectName("treeView")
        self.treeView.header().setVisible(False)
        self.verticalLayout.addWidget(self.treeView)
        self.dialogButtonBox = QtWidgets.QDialogButtonBox(AddSegmented)
        self.dialogButtonBox.setOrientation(QtCore.Qt.Horizontal)
        self.dialogButtonBox.setStandardButtons(QtWidgets.QDialogButtonBox.Cancel|QtWidgets.QDialogButtonBox.Ok)
        self.dialogButtonBox.setObjectName("dialogButtonBox")
        self.verticalLayout.addWidget(self.dialogButtonBox)

        self.retranslateUi(AddSegmented)
        QtCore.QObject.connect(self.dialogButtonBox, QtCore.SIGNAL("accepted()"), AddSegmented.accept)
        QtCore.QObject.connect(self.dialogButtonBox, QtCore.SIGNAL("rejected()"), AddSegmented.reject)
        QtCore.QMetaObject.connectSlotsByName(AddSegmented)

    def retranslateUi(self, AddSegmented):
        AddSegmented.setWindowTitle(_translate("AddSegmented", "Add structures", None))
        self.label.setText(_translate("AddSegmented", "Select Structures to Add", None))


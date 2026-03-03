# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'E:\braviz\braviz\interaction\qt_guis\load_logic_bundle.ui'
#
# Created by: PyQt5 (migrado desde PyQt4) 4.11.4
#
# WARNING! All changes made in this file will be lost!

from PyQt5 import QtCore, QtGui, QtWidgets

_translate = QtCore.QCoreApplication.translate
class Ui_LoadLogicDialog(object):
    def setupUi(self, LoadLogicDialog):
        LoadLogicDialog.setObjectName("LoadLogicDialog")
        LoadLogicDialog.setWindowModality(QtCore.Qt.ApplicationModal)
        LoadLogicDialog.resize(611, 443)
        LoadLogicDialog.setSizeGripEnabled(True)
        LoadLogicDialog.setModal(True)
        self.verticalLayout = QtWidgets.QVBoxLayout(LoadLogicDialog)
        self.verticalLayout.setObjectName("verticalLayout")
        self.frame = QtWidgets.QFrame(LoadLogicDialog)
        self.frame.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.frame.setFrameShadow(QtWidgets.QFrame.Raised)
        self.frame.setObjectName("frame")
        self.gridLayout = QtWidgets.QGridLayout(self.frame)
        self.gridLayout.setObjectName("gridLayout")
        self.listView = QtWidgets.QListView(self.frame)
        self.listView.setAlternatingRowColors(True)
        self.listView.setSelectionRectVisible(True)
        self.listView.setObjectName("listView")
        self.gridLayout.addWidget(self.listView, 1, 0, 1, 1)
        self.treeView = QtWidgets.QTreeView(self.frame)
        self.treeView.setAlternatingRowColors(True)
        self.treeView.setSelectionMode(QtWidgets.QAbstractItemView.NoSelection)
        self.treeView.setObjectName("treeView")
        self.treeView.header().setVisible(False)
        self.gridLayout.addWidget(self.treeView, 1, 1, 1, 1)
        self.label = QtWidgets.QLabel(self.frame)
        self.label.setObjectName("label")
        self.gridLayout.addWidget(self.label, 0, 0, 1, 1)
        self.label_2 = QtWidgets.QLabel(self.frame)
        self.label_2.setObjectName("label_2")
        self.gridLayout.addWidget(self.label_2, 0, 1, 1, 1)
        self.verticalLayout.addWidget(self.frame)
        self.buttonBox = QtWidgets.QDialogButtonBox(LoadLogicDialog)
        self.buttonBox.setOrientation(QtCore.Qt.Horizontal)
        self.buttonBox.setStandardButtons(QtWidgets.QDialogButtonBox.Cancel|QtWidgets.QDialogButtonBox.Open)
        self.buttonBox.setObjectName("buttonBox")
        self.verticalLayout.addWidget(self.buttonBox)

        self.retranslateUi(LoadLogicDialog)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL("accepted()"), LoadLogicDialog.accept)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL("rejected()"), LoadLogicDialog.reject)
        QtCore.QMetaObject.connectSlotsByName(LoadLogicDialog)

    def retranslateUi(self, LoadLogicDialog):
        LoadLogicDialog.setWindowTitle(_translate("LoadLogicDialog", "Load Logic Bundle", None))
        self.label.setText(_translate("LoadLogicDialog", "Select Bundle:", None))
        self.label_2.setText(_translate("LoadLogicDialog", "Preview", None))


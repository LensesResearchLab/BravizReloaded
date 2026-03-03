# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'E:\braviz\braviz\interaction\qt_guis\interactions_dialog.ui'
#
# Created by: PyQt5 (migrado desde PyQt4) 4.11.4
#
# WARNING! All changes made in this file will be lost!

from PyQt5 import QtCore, QtGui, QtWidgets

_translate = QtCore.QCoreApplication.translate
class Ui_InteractionsDiealog(object):
    def setupUi(self, InteractionsDiealog):
        InteractionsDiealog.setObjectName("InteractionsDiealog")
        InteractionsDiealog.resize(756, 643)
        self.verticalLayout = QtWidgets.QVBoxLayout(InteractionsDiealog)
        self.verticalLayout.setObjectName("verticalLayout")
        self.label = QtWidgets.QLabel(InteractionsDiealog)
        self.label.setObjectName("label")
        self.verticalLayout.addWidget(self.label)
        self.reg_view = QtWidgets.QTableView(InteractionsDiealog)
        self.reg_view.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.reg_view.setObjectName("reg_view")
        self.reg_view.horizontalHeader().setStretchLastSection(True)
        self.verticalLayout.addWidget(self.reg_view)
        self.frame = QtWidgets.QFrame(InteractionsDiealog)
        self.frame.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.frame.setFrameShadow(QtWidgets.QFrame.Raised)
        self.frame.setObjectName("frame")
        self.horizontalLayout = QtWidgets.QHBoxLayout(self.frame)
        self.horizontalLayout.setContentsMargins(0, -1, 0, -1)
        self.horizontalLayout.setObjectName("horizontalLayout")
        self.add_single_button = QtWidgets.QPushButton(self.frame)
        self.add_single_button.setObjectName("add_single_button")
        self.horizontalLayout.addWidget(self.add_single_button)
        self.add_all_button = QtWidgets.QPushButton(self.frame)
        self.add_all_button.setObjectName("add_all_button")
        self.horizontalLayout.addWidget(self.add_all_button)
        self.verticalLayout.addWidget(self.frame)
        self.label_2 = QtWidgets.QLabel(InteractionsDiealog)
        self.label_2.setObjectName("label_2")
        self.verticalLayout.addWidget(self.label_2)
        self.full_view = QtWidgets.QTableView(InteractionsDiealog)
        self.full_view.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.full_view.setSelectionMode(QtWidgets.QAbstractItemView.MultiSelection)
        self.full_view.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.full_view.setObjectName("full_view")
        self.full_view.horizontalHeader().setStretchLastSection(True)
        self.verticalLayout.addWidget(self.full_view)

        self.retranslateUi(InteractionsDiealog)
        QtCore.QMetaObject.connectSlotsByName(InteractionsDiealog)

    def retranslateUi(self, InteractionsDiealog):
        InteractionsDiealog.setWindowTitle(_translate("InteractionsDiealog", "Dialog", None))
        self.label.setText(_translate("InteractionsDiealog", "Regressors", None))
        self.add_single_button.setText(_translate("InteractionsDiealog", "Add Single Term", None))
        self.add_all_button.setText(_translate("InteractionsDiealog", "Add all combinations", None))
        self.label_2.setText(_translate("InteractionsDiealog", "Interactions", None))


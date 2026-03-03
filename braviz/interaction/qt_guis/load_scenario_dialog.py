# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'E:\braviz\braviz\interaction\qt_guis\load_scenario_dialog.ui'
#
# Created by: PyQt5 (migrado desde PyQt4) 4.11.4
#
# WARNING! All changes made in this file will be lost!

from PyQt5 import QtCore, QtGui, QtWidgets

_translate = QtCore.QCoreApplication.translate
class Ui_LoadScenarioDialog(object):
    def setupUi(self, LoadScenarioDialog):
        LoadScenarioDialog.setObjectName("LoadScenarioDialog")
        LoadScenarioDialog.resize(836, 479)
        LoadScenarioDialog.setModal(True)
        self.verticalLayout = QtWidgets.QVBoxLayout(LoadScenarioDialog)
        self.verticalLayout.setObjectName("verticalLayout")
        self.frame = QtWidgets.QFrame(LoadScenarioDialog)
        self.frame.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.frame.setFrameShadow(QtWidgets.QFrame.Raised)
        self.frame.setObjectName("frame")
        self.horizontalLayout = QtWidgets.QHBoxLayout(self.frame)
        self.horizontalLayout.setObjectName("horizontalLayout")
        self.scenarios_table = QtWidgets.QTableView(self.frame)
        self.scenarios_table.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.scenarios_table.setAlternatingRowColors(True)
        self.scenarios_table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.scenarios_table.setSortingEnabled(True)
        self.scenarios_table.setObjectName("scenarios_table")
        self.scenarios_table.horizontalHeader().setStretchLastSection(True)
        self.scenarios_table.verticalHeader().setVisible(False)
        self.horizontalLayout.addWidget(self.scenarios_table)
        self.screen_shot_label = QtWidgets.QLabel(self.frame)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Preferred)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.screen_shot_label.sizePolicy().hasHeightForWidth())
        self.screen_shot_label.setSizePolicy(sizePolicy)
        self.screen_shot_label.setMinimumSize(QtCore.QSize(300, 0))
        self.screen_shot_label.setMaximumSize(QtCore.QSize(300, 16777215))
        self.screen_shot_label.setAlignment(QtCore.Qt.AlignCenter)
        self.screen_shot_label.setObjectName("screen_shot_label")
        self.horizontalLayout.addWidget(self.screen_shot_label)
        self.verticalLayout.addWidget(self.frame)
        self.buttonBox = QtWidgets.QDialogButtonBox(LoadScenarioDialog)
        self.buttonBox.setStandardButtons(QtWidgets.QDialogButtonBox.Cancel|QtWidgets.QDialogButtonBox.Ok)
        self.buttonBox.setObjectName("buttonBox")
        self.verticalLayout.addWidget(self.buttonBox)

        self.retranslateUi(LoadScenarioDialog)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL("accepted()"), LoadScenarioDialog.accept)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL("rejected()"), LoadScenarioDialog.reject)
        QtCore.QMetaObject.connectSlotsByName(LoadScenarioDialog)

    def retranslateUi(self, LoadScenarioDialog):
        LoadScenarioDialog.setWindowTitle(_translate("LoadScenarioDialog", "Load Scenario", None))
        self.screen_shot_label.setText(_translate("LoadScenarioDialog", "Screenshot", None))


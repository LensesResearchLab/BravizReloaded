# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'E:\braviz\braviz\interaction\qt_guis\ortho_measure_start.ui'
#
# Created by: PyQt5 (migrado desde PyQt4) 4.11.4
#
# WARNING! All changes made in this file will be lost!

from PyQt5 import QtCore, QtGui, QtWidgets

_translate = QtCore.QCoreApplication.translate
class Ui_OpenMeasureApp(object):
    def setupUi(self, OpenMeasureApp):
        OpenMeasureApp.setObjectName("OpenMeasureApp")
        OpenMeasureApp.setWindowModality(QtCore.Qt.ApplicationModal)
        OpenMeasureApp.resize(400, 300)
        OpenMeasureApp.setModal(True)
        self.verticalLayout = QtWidgets.QVBoxLayout(OpenMeasureApp)
        self.verticalLayout.setObjectName("verticalLayout")
        self.frame = QtWidgets.QFrame(OpenMeasureApp)
        self.frame.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.frame.setFrameShadow(QtWidgets.QFrame.Raised)
        self.frame.setObjectName("frame")
        self.gridLayout = QtWidgets.QGridLayout(self.frame)
        self.gridLayout.setObjectName("gridLayout")
        self.load_roi_button = QtWidgets.QPushButton(self.frame)
        self.load_roi_button.setObjectName("load_roi_button")
        self.gridLayout.addWidget(self.load_roi_button, 1, 2, 1, 1)
        self.new_roi_button = QtWidgets.QPushButton(self.frame)
        self.new_roi_button.setObjectName("new_roi_button")
        self.gridLayout.addWidget(self.new_roi_button, 0, 2, 1, 1)
        self.load_scenario = QtWidgets.QPushButton(self.frame)
        self.load_scenario.setObjectName("load_scenario")
        self.gridLayout.addWidget(self.load_scenario, 2, 2, 1, 1)
        self.verticalLayout.addWidget(self.frame)

        self.retranslateUi(OpenMeasureApp)
        QtCore.QMetaObject.connectSlotsByName(OpenMeasureApp)

    def retranslateUi(self, OpenMeasureApp):
        OpenMeasureApp.setWindowTitle(_translate("OpenMeasureApp", "Measure", None))
        self.load_roi_button.setText(_translate("OpenMeasureApp", "Load Measure", None))
        self.new_roi_button.setText(_translate("OpenMeasureApp", "New Measure", None))
        self.load_scenario.setText(_translate("OpenMeasureApp", "Load Scenario", None))


# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'E:\braviz\braviz\interaction\qt_guis\nominal_details_frame.ui'
#
# Created by: PyQt5 (migrado desde PyQt4) 4.11.4
#
# WARNING! All changes made in this file will be lost!

from PyQt5 import QtCore, QtGui, QtWidgets

_translate = QtCore.QCoreApplication.translate
class Ui_nominal_details_frame(object):
    def setupUi(self, nominal_details_frame):
        nominal_details_frame.setObjectName("nominal_details_frame")
        nominal_details_frame.setFrameShape(QtWidgets.QFrame.NoFrame)
        nominal_details_frame.setFrameShadow(QtWidgets.QFrame.Raised)
        self.verticalLayout = QtWidgets.QVBoxLayout(nominal_details_frame)
        self.verticalLayout.setObjectName("verticalLayout")
        self.labels_names_table = QtWidgets.QTableView(nominal_details_frame)
        self.labels_names_table.setObjectName("labels_names_table")
        self.labels_names_table.horizontalHeader().setStretchLastSection(True)
        self.labels_names_table.verticalHeader().setStretchLastSection(False)
        self.verticalLayout.addWidget(self.labels_names_table)

        self.retranslateUi(nominal_details_frame)
        QtCore.QMetaObject.connectSlotsByName(nominal_details_frame)

    def retranslateUi(self, nominal_details_frame):
        pass


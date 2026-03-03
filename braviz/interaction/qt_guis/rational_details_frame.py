# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'E:\braviz\braviz\interaction\qt_guis\rational_details_frame.ui'
#
# Created by: PyQt5 (migrado desde PyQt4) 4.11.4
#
# WARNING! All changes made in this file will be lost!

from PyQt5 import QtCore, QtGui, QtWidgets

_translate = QtCore.QCoreApplication.translate
class Ui_rational_details(object):
    def setupUi(self, rational_details):
        rational_details.setObjectName("rational_details")
        rational_details.resize(405, 231)
        rational_details.setFrameShape(QtWidgets.QFrame.NoFrame)
        rational_details.setFrameShadow(QtWidgets.QFrame.Raised)
        self.gridLayout = QtWidgets.QGridLayout(rational_details)
        self.gridLayout.setObjectName("gridLayout")
        self.optimum_val = QtWidgets.QSpinBox(rational_details)
        self.optimum_val.setMaximum(100)
        self.optimum_val.setObjectName("optimum_val")
        self.gridLayout.addWidget(self.optimum_val, 2, 1, 1, 1)
        self.label_3 = QtWidgets.QLabel(rational_details)
        self.label_3.setObjectName("label_3")
        self.gridLayout.addWidget(self.label_3, 2, 0, 1, 1)
        self.label_4 = QtWidgets.QLabel(rational_details)
        self.label_4.setAlignment(QtCore.Qt.AlignRight|QtCore.Qt.AlignTrailing|QtCore.Qt.AlignVCenter)
        self.label_4.setObjectName("label_4")
        self.gridLayout.addWidget(self.label_4, 2, 2, 1, 1)
        self.horizontalSlider = QtWidgets.QSlider(rational_details)
        self.horizontalSlider.setLocale(QtCore.QLocale(QtCore.QLocale.English, QtCore.QLocale.UnitedStates))
        self.horizontalSlider.setMaximum(100)
        self.horizontalSlider.setPageStep(10)
        self.horizontalSlider.setOrientation(QtCore.Qt.Horizontal)
        self.horizontalSlider.setTickPosition(QtWidgets.QSlider.NoTicks)
        self.horizontalSlider.setObjectName("horizontalSlider")
        self.gridLayout.addWidget(self.horizontalSlider, 4, 0, 1, 7)
        spacerItem = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.gridLayout.addItem(spacerItem, 5, 0, 1, 1)
        self.label = QtWidgets.QLabel(rational_details)
        self.label.setObjectName("label")
        self.gridLayout.addWidget(self.label, 1, 0, 1, 1)
        self.minimum_val = QtWidgets.QDoubleSpinBox(rational_details)
        self.minimum_val.setMaximum(9999.0)
        self.minimum_val.setObjectName("minimum_val")
        self.gridLayout.addWidget(self.minimum_val, 1, 1, 1, 1)
        self.label_2 = QtWidgets.QLabel(rational_details)
        self.label_2.setObjectName("label_2")
        self.gridLayout.addWidget(self.label_2, 1, 4, 1, 1)
        self.maximum_val = QtWidgets.QDoubleSpinBox(rational_details)
        self.maximum_val.setMaximum(9999999.0)
        self.maximum_val.setObjectName("maximum_val")
        self.gridLayout.addWidget(self.maximum_val, 1, 5, 1, 1)
        spacerItem1 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout.addItem(spacerItem1, 1, 3, 1, 1)
        self.optimum_real_value = QtWidgets.QLabel(rational_details)
        self.optimum_real_value.setObjectName("optimum_real_value")
        self.gridLayout.addWidget(self.optimum_real_value, 2, 3, 1, 1)
        self.label.setBuddy(self.minimum_val)
        self.label_2.setBuddy(self.maximum_val)

        self.retranslateUi(rational_details)
        QtCore.QObject.connect(self.optimum_val, QtCore.SIGNAL("valueChanged(int)"), self.horizontalSlider.setValue)
        QtCore.QObject.connect(self.horizontalSlider, QtCore.SIGNAL("valueChanged(int)"), self.optimum_val.setValue)
        QtCore.QMetaObject.connectSlotsByName(rational_details)

    def retranslateUi(self, rational_details):
        rational_details.setWindowTitle(_translate("rational_details", "Frame", None))
        self.optimum_val.setSuffix(_translate("rational_details", "%", None))
        self.label_3.setToolTip(_translate("rational_details", "Select the optimal value for this value, the value that would be considered \"good\"", None))
        self.label_3.setText(_translate("rational_details", "Optimum", None))
        self.label_4.setText(_translate("rational_details", " = ", None))
        self.label.setToolTip(_translate("rational_details", "Select the expected minimum value for this variable", None))
        self.label.setText(_translate("rational_details", "Minimum", None))
        self.label_2.setToolTip(_translate("rational_details", "Select the expected maximum value for this variable", None))
        self.label_2.setText(_translate("rational_details", "Maximum", None))
        self.optimum_real_value.setText(_translate("rational_details", "0", None))


# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'E:\braviz\braviz\interaction\qt_guis\new_roi.ui'
#
# Created by: PyQt5 (migrado desde PyQt4) 4.11.4
#
# WARNING! All changes made in this file will be lost!

from PyQt5 import QtCore, QtGui, QtWidgets

_translate = QtCore.QCoreApplication.translate
class Ui_NewRoi(object):
    def setupUi(self, NewRoi):
        NewRoi.setObjectName("NewRoi")
        NewRoi.setWindowModality(QtCore.Qt.ApplicationModal)
        NewRoi.resize(400, 300)
        NewRoi.setModal(True)
        self.verticalLayout = QtWidgets.QVBoxLayout(NewRoi)
        self.verticalLayout.setObjectName("verticalLayout")
        self.frame = QtWidgets.QFrame(NewRoi)
        self.frame.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.frame.setFrameShadow(QtWidgets.QFrame.Raised)
        self.frame.setObjectName("frame")
        self.formLayout = QtWidgets.QFormLayout(self.frame)
        self.formLayout.setObjectName("formLayout")
        self.label = QtWidgets.QLabel(self.frame)
        self.label.setObjectName("label")
        self.formLayout.setWidget(0, QtWidgets.QFormLayout.LabelRole, self.label)
        self.label_2 = QtWidgets.QLabel(self.frame)
        self.label_2.setObjectName("label_2")
        self.formLayout.setWidget(1, QtWidgets.QFormLayout.LabelRole, self.label_2)
        self.label_3 = QtWidgets.QLabel(self.frame)
        self.label_3.setObjectName("label_3")
        self.formLayout.setWidget(2, QtWidgets.QFormLayout.LabelRole, self.label_3)
        self.roi_name = QtWidgets.QLineEdit(self.frame)
        self.roi_name.setObjectName("roi_name")
        self.formLayout.setWidget(0, QtWidgets.QFormLayout.FieldRole, self.roi_name)
        self.roi_desc = QtWidgets.QPlainTextEdit(self.frame)
        self.roi_desc.setObjectName("roi_desc")
        self.formLayout.setWidget(2, QtWidgets.QFormLayout.FieldRole, self.roi_desc)
        self.roi_space = QtWidgets.QComboBox(self.frame)
        self.roi_space.setObjectName("roi_space")
        self.roi_space.addItem("")
        self.roi_space.addItem("")
        self.roi_space.addItem("")
        self.roi_space.addItem("")
        self.formLayout.setWidget(1, QtWidgets.QFormLayout.FieldRole, self.roi_space)
        self.error_msg = QtWidgets.QLabel(self.frame)
        font = QtGui.QFont()
        font.setBold(False)
        font.setWeight(50)
        self.error_msg.setFont(font)
        self.error_msg.setStyleSheet("#error_msg{color: rgb(255, 0, 0);}")
        self.error_msg.setObjectName("error_msg")
        self.formLayout.setWidget(3, QtWidgets.QFormLayout.SpanningRole, self.error_msg)
        self.verticalLayout.addWidget(self.frame)
        self.dialogButtonBox = QtWidgets.QDialogButtonBox(NewRoi)
        self.dialogButtonBox.setOrientation(QtCore.Qt.Horizontal)
        self.dialogButtonBox.setStandardButtons(QtWidgets.QDialogButtonBox.Cancel|QtWidgets.QDialogButtonBox.Save)
        self.dialogButtonBox.setObjectName("dialogButtonBox")
        self.verticalLayout.addWidget(self.dialogButtonBox)
        self.label.setBuddy(self.roi_name)
        self.label_2.setBuddy(self.roi_space)
        self.label_3.setBuddy(self.roi_desc)

        self.retranslateUi(NewRoi)
        self.roi_space.setCurrentIndex(1)
        QtCore.QObject.connect(self.dialogButtonBox, QtCore.SIGNAL("accepted()"), NewRoi.accept)
        QtCore.QObject.connect(self.dialogButtonBox, QtCore.SIGNAL("rejected()"), NewRoi.reject)
        QtCore.QMetaObject.connectSlotsByName(NewRoi)
        NewRoi.setTabOrder(self.roi_name, self.roi_space)
        NewRoi.setTabOrder(self.roi_space, self.roi_desc)
        NewRoi.setTabOrder(self.roi_desc, self.dialogButtonBox)

    def retranslateUi(self, NewRoi):
        NewRoi.setWindowTitle(_translate("NewRoi", "Create New ROI", None))
        self.label.setText(_translate("NewRoi", "Roi Name:", None))
        self.label_2.setText(_translate("NewRoi", "Coordinate Space:", None))
        self.label_3.setText(_translate("NewRoi", "Description:", None))
        self.roi_space.setItemText(0, _translate("NewRoi", "Subject", None))
        self.roi_space.setItemText(1, _translate("NewRoi", "Talairach", None))
        self.roi_space.setItemText(2, _translate("NewRoi", "Dartel", None))
        self.roi_space.setItemText(3, _translate("NewRoi", "Diff", None))
        self.error_msg.setText(_translate("NewRoi", "Invalid Name", None))


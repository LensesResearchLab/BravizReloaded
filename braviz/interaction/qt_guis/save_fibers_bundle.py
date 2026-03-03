# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'E:\braviz\braviz\interaction\qt_guis\save_fibers_bundle.ui'
#
# Created by: PyQt5 (migrado desde PyQt4) 4.11.4
#
# WARNING! All changes made in this file will be lost!

from PyQt5 import QtCore, QtGui, QtWidgets

_translate = QtCore.QCoreApplication.translate
class Ui_SaveBundleDialog(object):
    def setupUi(self, SaveBundleDialog):
        SaveBundleDialog.setObjectName("SaveBundleDialog")
        SaveBundleDialog.resize(400, 300)
        self.verticalLayout = QtWidgets.QVBoxLayout(SaveBundleDialog)
        self.verticalLayout.setObjectName("verticalLayout")
        self.frame = QtWidgets.QFrame(SaveBundleDialog)
        self.frame.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.frame.setFrameShadow(QtWidgets.QFrame.Raised)
        self.frame.setObjectName("frame")
        self.formLayout = QtWidgets.QFormLayout(self.frame)
        self.formLayout.setFieldGrowthPolicy(QtWidgets.QFormLayout.AllNonFixedFieldsGrow)
        self.formLayout.setVerticalSpacing(7)
        self.formLayout.setObjectName("formLayout")
        self.label = QtWidgets.QLabel(self.frame)
        self.label.setObjectName("label")
        self.formLayout.setWidget(0, QtWidgets.QFormLayout.LabelRole, self.label)
        self.lineEdit = QtWidgets.QLineEdit(self.frame)
        self.lineEdit.setObjectName("lineEdit")
        self.formLayout.setWidget(0, QtWidgets.QFormLayout.FieldRole, self.lineEdit)
        self.error_message = QtWidgets.QLabel(self.frame)
        self.error_message.setStyleSheet("color: rgb(255, 0, 0);")
        self.error_message.setObjectName("error_message")
        self.formLayout.setWidget(1, QtWidgets.QFormLayout.FieldRole, self.error_message)
        self.label_2 = QtWidgets.QLabel(self.frame)
        self.label_2.setObjectName("label_2")
        self.formLayout.setWidget(2, QtWidgets.QFormLayout.LabelRole, self.label_2)
        self.operation_label = QtWidgets.QLabel(self.frame)
        self.operation_label.setObjectName("operation_label")
        self.formLayout.setWidget(2, QtWidgets.QFormLayout.FieldRole, self.operation_label)
        self.label_3 = QtWidgets.QLabel(self.frame)
        self.label_3.setObjectName("label_3")
        self.formLayout.setWidget(3, QtWidgets.QFormLayout.LabelRole, self.label_3)
        self.structures_list = QtWidgets.QPlainTextEdit(self.frame)
        self.structures_list.setEnabled(True)
        self.structures_list.setReadOnly(True)
        self.structures_list.setObjectName("structures_list")
        self.formLayout.setWidget(3, QtWidgets.QFormLayout.FieldRole, self.structures_list)
        self.save_succesful = QtWidgets.QLabel(self.frame)
        self.save_succesful.setObjectName("save_succesful")
        self.formLayout.setWidget(4, QtWidgets.QFormLayout.FieldRole, self.save_succesful)
        self.verticalLayout.addWidget(self.frame)
        self.buttonBox = QtWidgets.QDialogButtonBox(SaveBundleDialog)
        self.buttonBox.setLocale(QtCore.QLocale(QtCore.QLocale.English, QtCore.QLocale.UnitedStates))
        self.buttonBox.setOrientation(QtCore.Qt.Horizontal)
        self.buttonBox.setStandardButtons(QtWidgets.QDialogButtonBox.Cancel|QtWidgets.QDialogButtonBox.Ok|QtWidgets.QDialogButtonBox.Save)
        self.buttonBox.setCenterButtons(False)
        self.buttonBox.setObjectName("buttonBox")
        self.verticalLayout.addWidget(self.buttonBox)
        self.label.setBuddy(self.lineEdit)

        self.retranslateUi(SaveBundleDialog)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL("rejected()"), SaveBundleDialog.reject)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL("accepted()"), SaveBundleDialog.accept)
        QtCore.QMetaObject.connectSlotsByName(SaveBundleDialog)

    def retranslateUi(self, SaveBundleDialog):
        SaveBundleDialog.setWindowTitle(_translate("SaveBundleDialog", "Save Bundle", None))
        self.label.setText(_translate("SaveBundleDialog", "Bundle Name: ", None))
        self.error_message.setText(_translate("SaveBundleDialog", "Error", None))
        self.label_2.setText(_translate("SaveBundleDialog", "Operation: ", None))
        self.operation_label.setText(_translate("SaveBundleDialog", "<or/and>", None))
        self.label_3.setText(_translate("SaveBundleDialog", "Structures:", None))
        self.save_succesful.setText(_translate("SaveBundleDialog", "Save Succesful", None))


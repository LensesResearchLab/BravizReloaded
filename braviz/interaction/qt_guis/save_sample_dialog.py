# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'E:\braviz\braviz\interaction\qt_guis\save_sample_dialog.ui'
#
# Created by: PyQt5 (migrado desde PyQt4) 4.11.4
#
# WARNING! All changes made in this file will be lost!

from PyQt5 import QtCore, QtGui, QtWidgets

_translate = QtCore.QCoreApplication.translate
class Ui_SaveSample(object):
    def setupUi(self, SaveSample):
        SaveSample.setObjectName("SaveSample")
        SaveSample.setWindowModality(QtCore.Qt.ApplicationModal)
        SaveSample.resize(400, 300)
        self.verticalLayout = QtWidgets.QVBoxLayout(SaveSample)
        self.verticalLayout.setObjectName("verticalLayout")
        self.frame = QtWidgets.QFrame(SaveSample)
        self.frame.setFrameShape(QtWidgets.QFrame.NoFrame)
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
        self.sample_name = QtWidgets.QLineEdit(self.frame)
        self.sample_name.setObjectName("sample_name")
        self.formLayout.setWidget(0, QtWidgets.QFormLayout.FieldRole, self.sample_name)
        self.sample_description = QtWidgets.QPlainTextEdit(self.frame)
        self.sample_description.setObjectName("sample_description")
        self.formLayout.setWidget(1, QtWidgets.QFormLayout.FieldRole, self.sample_description)
        self.sample_contents = QtWidgets.QPlainTextEdit(self.frame)
        self.sample_contents.setReadOnly(True)
        self.sample_contents.setObjectName("sample_contents")
        self.formLayout.setWidget(2, QtWidgets.QFormLayout.FieldRole, self.sample_contents)
        self.verticalLayout.addWidget(self.frame)
        self.buttonBox = QtWidgets.QDialogButtonBox(SaveSample)
        self.buttonBox.setLocale(QtCore.QLocale(QtCore.QLocale.English, QtCore.QLocale.UnitedStates))
        self.buttonBox.setOrientation(QtCore.Qt.Horizontal)
        self.buttonBox.setStandardButtons(QtWidgets.QDialogButtonBox.Cancel|QtWidgets.QDialogButtonBox.Save)
        self.buttonBox.setObjectName("buttonBox")
        self.verticalLayout.addWidget(self.buttonBox)

        self.retranslateUi(SaveSample)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL("accepted()"), SaveSample.accept)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL("rejected()"), SaveSample.reject)
        QtCore.QMetaObject.connectSlotsByName(SaveSample)

    def retranslateUi(self, SaveSample):
        SaveSample.setWindowTitle(_translate("SaveSample", "Save sample", None))
        self.label.setText(_translate("SaveSample", "Sample Name:", None))
        self.label_2.setText(_translate("SaveSample", "Sample Description:", None))
        self.label_3.setText(_translate("SaveSample", "Sample Contents:", None))


# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'E:\braviz\braviz\interaction\qt_guis\save_scenario_dialog.ui'
#
# Created by: PyQt5 (migrado desde PyQt4) 4.11.4
#
# WARNING! All changes made in this file will be lost!

from PyQt5 import QtCore, QtGui, QtWidgets

_translate = QtCore.QCoreApplication.translate
class Ui_SaveScenarioDialog(object):
    def setupUi(self, SaveScenarioDialog):
        SaveScenarioDialog.setObjectName("SaveScenarioDialog")
        SaveScenarioDialog.resize(400, 300)
        SaveScenarioDialog.setSizeGripEnabled(True)
        SaveScenarioDialog.setModal(True)
        self.verticalLayout = QtWidgets.QVBoxLayout(SaveScenarioDialog)
        self.verticalLayout.setObjectName("verticalLayout")
        self.frame = QtWidgets.QFrame(SaveScenarioDialog)
        self.frame.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.frame.setFrameShadow(QtWidgets.QFrame.Raised)
        self.frame.setObjectName("frame")
        self.formLayout = QtWidgets.QFormLayout(self.frame)
        self.formLayout.setObjectName("formLayout")
        self.label = QtWidgets.QLabel(self.frame)
        self.label.setObjectName("label")
        self.formLayout.setWidget(1, QtWidgets.QFormLayout.LabelRole, self.label)
        self.scenario_name = QtWidgets.QLineEdit(self.frame)
        self.scenario_name.setObjectName("scenario_name")
        self.formLayout.setWidget(1, QtWidgets.QFormLayout.FieldRole, self.scenario_name)
        self.label_2 = QtWidgets.QLabel(self.frame)
        self.label_2.setObjectName("label_2")
        self.formLayout.setWidget(2, QtWidgets.QFormLayout.LabelRole, self.label_2)
        self.scn_description = QtWidgets.QPlainTextEdit(self.frame)
        self.scn_description.setObjectName("scn_description")
        self.formLayout.setWidget(2, QtWidgets.QFormLayout.FieldRole, self.scn_description)
        self.label_3 = QtWidgets.QLabel(self.frame)
        self.label_3.setObjectName("label_3")
        self.formLayout.setWidget(0, QtWidgets.QFormLayout.LabelRole, self.label_3)
        self.app_name = QtWidgets.QLineEdit(self.frame)
        self.app_name.setEnabled(False)
        self.app_name.setObjectName("app_name")
        self.formLayout.setWidget(0, QtWidgets.QFormLayout.FieldRole, self.app_name)
        self.verticalLayout.addWidget(self.frame)
        self.succesful_message = QtWidgets.QLabel(SaveScenarioDialog)
        self.succesful_message.setStyleSheet("color: rgb(0, 170, 0);")
        self.succesful_message.setObjectName("succesful_message")
        self.verticalLayout.addWidget(self.succesful_message)
        self.buttonBox = QtWidgets.QDialogButtonBox(SaveScenarioDialog)
        self.buttonBox.setLocale(QtCore.QLocale(QtCore.QLocale.English, QtCore.QLocale.UnitedStates))
        self.buttonBox.setOrientation(QtCore.Qt.Horizontal)
        self.buttonBox.setStandardButtons(QtWidgets.QDialogButtonBox.NoButton)
        self.buttonBox.setObjectName("buttonBox")
        self.verticalLayout.addWidget(self.buttonBox)
        self.label.setBuddy(self.scenario_name)
        self.label_2.setBuddy(self.scn_description)
        self.label_3.setBuddy(self.app_name)

        self.retranslateUi(SaveScenarioDialog)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL("accepted()"), SaveScenarioDialog.accept)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL("rejected()"), SaveScenarioDialog.reject)
        QtCore.QMetaObject.connectSlotsByName(SaveScenarioDialog)

    def retranslateUi(self, SaveScenarioDialog):
        SaveScenarioDialog.setWindowTitle(_translate("SaveScenarioDialog", "Save scenario", None))
        self.label.setText(_translate("SaveScenarioDialog", "Scenario Name:", None))
        self.label_2.setText(_translate("SaveScenarioDialog", "Description:", None))
        self.label_3.setText(_translate("SaveScenarioDialog", "Application: ", None))
        self.succesful_message.setText(_translate("SaveScenarioDialog", "Save Succesful", None))


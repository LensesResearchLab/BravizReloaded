# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'E:\braviz\braviz\interaction\qt_guis\roi_subject_change_confirm.ui'
#
# Created by: PyQt5 (migrado desde PyQt4) 4.11.4
#
# WARNING! All changes made in this file will be lost!

from PyQt5 import QtCore, QtGui, QtWidgets

_translate = QtCore.QCoreApplication.translate
class Ui_RoiConfirmChangeSubject(object):
    def setupUi(self, RoiConfirmChangeSubject):
        RoiConfirmChangeSubject.setObjectName("RoiConfirmChangeSubject")
        RoiConfirmChangeSubject.setWindowModality(QtCore.Qt.ApplicationModal)
        RoiConfirmChangeSubject.resize(400, 300)
        RoiConfirmChangeSubject.setModal(True)
        self.verticalLayout = QtWidgets.QVBoxLayout(RoiConfirmChangeSubject)
        self.verticalLayout.setObjectName("verticalLayout")
        self.label = QtWidgets.QLabel(RoiConfirmChangeSubject)
        self.label.setObjectName("label")
        self.verticalLayout.addWidget(self.label)
        self.buttonBox = QtWidgets.QDialogButtonBox(RoiConfirmChangeSubject)
        self.buttonBox.setOrientation(QtCore.Qt.Horizontal)
        self.buttonBox.setStandardButtons(QtWidgets.QDialogButtonBox.Cancel|QtWidgets.QDialogButtonBox.Discard|QtWidgets.QDialogButtonBox.Save)
        self.buttonBox.setObjectName("buttonBox")
        self.verticalLayout.addWidget(self.buttonBox)

        self.retranslateUi(RoiConfirmChangeSubject)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL("accepted()"), RoiConfirmChangeSubject.accept)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL("rejected()"), RoiConfirmChangeSubject.reject)
        QtCore.QMetaObject.connectSlotsByName(RoiConfirmChangeSubject)

    def retranslateUi(self, RoiConfirmChangeSubject):
        RoiConfirmChangeSubject.setWindowTitle(_translate("RoiConfirmChangeSubject", "Sphere Modified", None))
        self.label.setText(_translate("RoiConfirmChangeSubject", "Save changes to the current sphere?", None))


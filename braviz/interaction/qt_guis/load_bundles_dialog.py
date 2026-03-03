# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'E:\braviz\braviz\interaction\qt_guis\load_bundles_dialog.ui'
#
# Created by: PyQt5 (migrado desde PyQt4) 4.11.4
#
# WARNING! All changes made in this file will be lost!

from PyQt5 import QtCore, QtGui, QtWidgets

_translate = QtCore.QCoreApplication.translate
class Ui_LoadBundles(object):
    def setupUi(self, LoadBundles):
        LoadBundles.setObjectName("LoadBundles")
        LoadBundles.resize(400, 300)
        self.verticalLayout = QtWidgets.QVBoxLayout(LoadBundles)
        self.verticalLayout.setObjectName("verticalLayout")
        self.all_bundles_list_view = QtWidgets.QListView(LoadBundles)
        self.all_bundles_list_view.setObjectName("all_bundles_list_view")
        self.verticalLayout.addWidget(self.all_bundles_list_view)
        self.buttonBox = QtWidgets.QDialogButtonBox(LoadBundles)
        self.buttonBox.setOrientation(QtCore.Qt.Horizontal)
        self.buttonBox.setStandardButtons(QtWidgets.QDialogButtonBox.Cancel|QtWidgets.QDialogButtonBox.Ok)
        self.buttonBox.setObjectName("buttonBox")
        self.verticalLayout.addWidget(self.buttonBox)

        self.retranslateUi(LoadBundles)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL("accepted()"), LoadBundles.accept)
        QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL("rejected()"), LoadBundles.reject)
        QtCore.QMetaObject.connectSlotsByName(LoadBundles)

    def retranslateUi(self, LoadBundles):
        LoadBundles.setWindowTitle(_translate("LoadBundles", "Select bundles to add", None))


# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'E:\braviz\braviz\interaction\qt_guis\parallel_coordinates.ui'
#
# Created by: PyQt5 (migrado desde PyQt4) 4.11.4
#
# WARNING! All changes made in this file will be lost!

from PyQt5 import QtCore, QtGui, QtWidgets

_translate = QtCore.QCoreApplication.translate
class Ui_parallel_coordinates(object):
    def setupUi(self, parallel_coordinates):
        parallel_coordinates.setObjectName("parallel_coordinates")
        parallel_coordinates.resize(800, 600)
        icon = QtGui.QIcon()
        icon.addPixmap(QtGui.QPixmap(":/icons/parallel_coords_logo.png"), QtGui.QIcon.Normal, QtGui.QIcon.Off)
        parallel_coordinates.setWindowIcon(icon)
        self.centralwidget = QtWidgets.QWidget(parallel_coordinates)
        self.centralwidget.setObjectName("centralwidget")
        self.horizontalLayout = QtWidgets.QHBoxLayout(self.centralwidget)
        self.horizontalLayout.setObjectName("horizontalLayout")
        self.splitter = QtWidgets.QSplitter(self.centralwidget)
        self.splitter.setOrientation(QtCore.Qt.Horizontal)
        self.splitter.setObjectName("splitter")
        self.frame = QtWidgets.QFrame(self.splitter)
        self.frame.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.frame.setFrameShadow(QtWidgets.QFrame.Raised)
        self.frame.setObjectName("frame")
        self.verticalLayout = QtWidgets.QVBoxLayout(self.frame)
        self.verticalLayout.setObjectName("verticalLayout")
        self.label = QtWidgets.QLabel(self.frame)
        self.label.setObjectName("label")
        self.verticalLayout.addWidget(self.label)
        self.cathegory_combo = QtWidgets.QComboBox(self.frame)
        self.cathegory_combo.setObjectName("cathegory_combo")
        self.verticalLayout.addWidget(self.cathegory_combo)
        self.label_2 = QtWidgets.QLabel(self.frame)
        self.label_2.setObjectName("label_2")
        self.verticalLayout.addWidget(self.label_2)
        self.search_box = QtWidgets.QLineEdit(self.frame)
        self.search_box.setObjectName("search_box")
        self.verticalLayout.addWidget(self.search_box)
        self.vars_list = QtWidgets.QListView(self.frame)
        self.vars_list.setObjectName("vars_list")
        self.verticalLayout.addWidget(self.vars_list)
        self.clear_button = QtWidgets.QPushButton(self.frame)
        self.clear_button.setObjectName("clear_button")
        self.verticalLayout.addWidget(self.clear_button)
        self.frame_2 = QtWidgets.QFrame(self.splitter)
        self.frame_2.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.frame_2.setFrameShadow(QtWidgets.QFrame.Raised)
        self.frame_2.setObjectName("frame_2")
        self.verticalLayout_2 = QtWidgets.QVBoxLayout(self.frame_2)
        self.verticalLayout_2.setObjectName("verticalLayout_2")
        self.url_label = QtWidgets.QLabel(self.frame_2)
        self.url_label.setTextFormat(QtCore.Qt.RichText)
        self.url_label.setOpenExternalLinks(True)
        self.url_label.setObjectName("url_label")
        self.verticalLayout_2.addWidget(self.url_label)
        self.webView = QtWebKit.QWebView(self.frame_2)
        self.webView.setUrl(QtCore.QUrl("about:blank"))
        self.webView.setObjectName("webView")
        self.verticalLayout_2.addWidget(self.webView)
        self.verticalLayout_2.setStretch(1, 1)
        self.horizontalLayout.addWidget(self.splitter)
        parallel_coordinates.setCentralWidget(self.centralwidget)
        self.menubar = QtWidgets.QMenuBar(parallel_coordinates)
        self.menubar.setGeometry(QtCore.QRect(0, 0, 800, 26))
        self.menubar.setObjectName("menubar")
        self.menuFile = QtWidgets.QMenu(self.menubar)
        self.menuFile.setObjectName("menuFile")
        parallel_coordinates.setMenuBar(self.menubar)
        self.statusbar = QtWidgets.QStatusBar(parallel_coordinates)
        self.statusbar.setObjectName("statusbar")
        parallel_coordinates.setStatusBar(self.statusbar)
        self.actionSelect_Sample = QtWidgets.QAction(parallel_coordinates)
        self.actionSelect_Sample.setObjectName("actionSelect_Sample")
        self.menuFile.addAction(self.actionSelect_Sample)
        self.menubar.addAction(self.menuFile.menuAction())

        self.retranslateUi(parallel_coordinates)
        QtCore.QMetaObject.connectSlotsByName(parallel_coordinates)

    def retranslateUi(self, parallel_coordinates):
        parallel_coordinates.setWindowTitle(_translate("parallel_coordinates", "Braviz - Parallel Coordinates", None))
        self.label.setText(_translate("parallel_coordinates", "Cathegories:", None))
        self.label_2.setText(_translate("parallel_coordinates", "Variables:", None))
        self.search_box.setPlaceholderText(_translate("parallel_coordinates", "Search", None))
        self.clear_button.setText(_translate("parallel_coordinates", "Clear", None))
        self.url_label.setText(_translate("parallel_coordinates", "<a href=\"http://127.0.0.1:8100\">click</a>", None))
        self.menuFile.setTitle(_translate("parallel_coordinates", "File", None))
        self.actionSelect_Sample.setText(_translate("parallel_coordinates", "Select Sample", None))

# TODO: QtWebKit fue removido en PyQt5; migrar a PyQtWebEngine si se necesita
# from PyQt5 import QtWebEngineWidgets
from . import resources_rc

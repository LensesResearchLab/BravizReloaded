"""
Script de migración automática PyQt4 -> PyQt5 para archivos generados por Qt Designer.

Uso:
    python scripts/migrate_pyqt4_to_pyqt5.py                     # modo diagnóstico (no modifica)
    python scripts/migrate_pyqt4_to_pyqt5.py --apply              # aplica los cambios

Qué hace:
    1. Reemplaza 'from PyQt4 import QtCore, QtGui'
       por 'from PyQt5 import QtCore, QtGui, QtWidgets'
    2. Elimina el bloque boilerplate _fromUtf8 (try/except)
    3. Reemplaza el bloque boilerplate _translate por una versión PyQt5
    4. Reemplaza _fromUtf8("texto") por "texto"
    5. Mueve widgets de QtGui.X a QtWidgets.X
    6. Reemplaza .setMargin(n) por .setContentsMargins(n, n, n, n)
"""

import os
import re
import sys
import glob

TARGET_DIR = os.path.join(
    os.path.dirname(__file__), "..", "braviz", "interaction", "qt_guis"
)

WIDGETS_IN_QTWIDGETS = {
    "QAbstractButton", "QAbstractItemDelegate", "QAbstractItemView",
    "QAbstractScrollArea", "QAbstractSlider", "QAbstractSpinBox",
    "QAction", "QActionGroup",
    "QApplication",
    "QBoxLayout",
    "QButtonGroup",
    "QCalendarWidget",
    "QCheckBox",
    "QColorDialog",
    "QColumnView",
    "QComboBox",
    "QCommandLinkButton",
    "QCompleter",
    "QDataWidgetMapper",
    "QDateEdit", "QDateTimeEdit",
    "QDesktopWidget",
    "QDial",
    "QDialog", "QDialogButtonBox",
    "QDockWidget",
    "QDoubleSpinBox",
    "QErrorMessage",
    "QFileDialog",
    "QFileIconProvider",
    "QFileSystemModel",
    "QFocusFrame",
    "QFontComboBox", "QFontDialog",
    "QFormLayout",
    "QFrame",
    "QGesture", "QGestureEvent", "QGestureRecognizer",
    "QGraphicsAnchor", "QGraphicsAnchorLayout", "QGraphicsBlurEffect",
    "QGraphicsColorizeEffect", "QGraphicsDropShadowEffect",
    "QGraphicsEffect", "QGraphicsEllipseItem", "QGraphicsGridLayout",
    "QGraphicsItem", "QGraphicsItemGroup", "QGraphicsLayout",
    "QGraphicsLayoutItem", "QGraphicsLineItem", "QGraphicsLinearLayout",
    "QGraphicsObject", "QGraphicsOpacityEffect", "QGraphicsPathItem",
    "QGraphicsPixmapItem", "QGraphicsPolygonItem",
    "QGraphicsProxyWidget", "QGraphicsRectItem", "QGraphicsRotation",
    "QGraphicsScale", "QGraphicsScene", "QGraphicsSceneContextMenuEvent",
    "QGraphicsSceneDragDropEvent", "QGraphicsSceneEvent",
    "QGraphicsSceneHelpEvent", "QGraphicsSceneHoverEvent",
    "QGraphicsSceneMouseEvent", "QGraphicsSceneMoveEvent",
    "QGraphicsSceneResizeEvent", "QGraphicsSceneWheelEvent",
    "QGraphicsSimpleTextItem", "QGraphicsTextItem",
    "QGraphicsTransform", "QGraphicsView", "QGraphicsWidget",
    "QGridLayout",
    "QGroupBox",
    "QHBoxLayout",
    "QHeaderView",
    "QInputDialog",
    "QItemDelegate", "QItemEditorCreatorBase", "QItemEditorFactory",
    "QKeyEventTransition",
    "QLCDNumber",
    "QLabel",
    "QLayout", "QLayoutItem",
    "QLineEdit",
    "QListView", "QListWidget", "QListWidgetItem",
    "QMainWindow",
    "QMdiArea", "QMdiSubWindow",
    "QMenu", "QMenuBar",
    "QMessageBox",
    "QMouseEventTransition",
    "QOpenGLWidget",
    "QPanGesture",
    "QPinchGesture",
    "QPlainTextDocumentLayout", "QPlainTextEdit",
    "QProgressBar", "QProgressDialog",
    "QPushButton",
    "QRadioButton",
    "QRubberBand",
    "QScrollArea", "QScrollBar",
    "QShortcut",
    "QSizeGrip", "QSizePolicy",
    "QSlider",
    "QSpacerItem",
    "QSpinBox",
    "QSplashScreen", "QSplitter", "QSplitterHandle",
    "QStackedLayout", "QStackedWidget",
    "QStatusBar",
    "QStyle", "QStyleFactory", "QStyleHintReturn",
    "QStyleHintReturnMask", "QStyleHintReturnVariant",
    "QStyleOption", "QStyleOptionButton", "QStyleOptionComboBox",
    "QStyleOptionComplex", "QStyleOptionDockWidget",
    "QStyleOptionFocusRect", "QStyleOptionFrame",
    "QStyleOptionGraphicsItem", "QStyleOptionGroupBox",
    "QStyleOptionHeader", "QStyleOptionMenuItem",
    "QStyleOptionProgressBar", "QStyleOptionRubberBand",
    "QStyleOptionSizeGrip", "QStyleOptionSlider",
    "QStyleOptionSpinBox", "QStyleOptionTab",
    "QStyleOptionTabBarBase", "QStyleOptionTabWidgetFrame",
    "QStyleOptionTitleBar", "QStyleOptionToolBar",
    "QStyleOptionToolBox", "QStyleOptionToolButton",
    "QStyleOptionViewItem", "QStylePainter",
    "QStyledItemDelegate",
    "QSwipeGesture",
    "QSystemTrayIcon",
    "QTabBar", "QTabWidget",
    "QTableView", "QTableWidget", "QTableWidgetItem",
    "QTableWidgetSelectionRange",
    "QTapAndHoldGesture", "QTapGesture",
    "QTextBrowser", "QTextEdit",
    "QTimeEdit",
    "QToolBar", "QToolBox", "QToolButton", "QToolTip",
    "QTreeView", "QTreeWidget", "QTreeWidgetItem",
    "QTreeWidgetItemIterator",
    "QUndoCommand", "QUndoGroup", "QUndoStack", "QUndoView",
    "QVBoxLayout",
    "QWhatsThis",
    "QWidget", "QWidgetAction", "QWidgetItem",
    "QWizard", "QWizardPage",
}

FROMUTF8_BLOCK = r"""try:
    _fromUtf8 = QtCore\.QString\.fromUtf8
except AttributeError:
    def _fromUtf8\(s\):
        return s
"""

TRANSLATE_BLOCK_RE = re.compile(
    r"try:\s*\n"
    r"\s+_encoding = QtGui\.QApplication\.UnicodeUTF8\s*\n"
    r"\s+def _translate\(context, text, disambig\):\s*\n"
    r"\s+return QtGui\.QApplication\.translate\(context, text, disambig, _encoding\)\s*\n"
    r"except AttributeError:\s*\n"
    r"\s+def _translate\(context, text, disambig\):\s*\n"
    r"\s+return QtGui\.QApplication\.translate\(context, text, disambig\)\s*\n",
    re.MULTILINE,
)

FROMUTF8_BLOCK_RE = re.compile(
    r"try:\s*\n"
    r"\s+_fromUtf8 = QtCore\.QString\.fromUtf8\s*\n"
    r"except AttributeError:\s*\n"
    r"\s+def _fromUtf8\(s\):\s*\n"
    r"\s+return s\s*\n",
    re.MULTILINE,
)

FROMUTF8_CALL_RE = re.compile(r'_fromUtf8\(("(?:[^"\\]|\\.)*")\)')

SET_MARGIN_RE = re.compile(r"\.setMargin\((\d+)\)")


def migrate_content(content, filename):
    changes = []
    original = content

    if "from PyQt4" not in content:
        return content, []

    # 1. Import
    old_import = "from PyQt4 import QtCore, QtGui"
    new_import = "from PyQt5 import QtCore, QtGui, QtWidgets"
    if old_import in content:
        content = content.replace(old_import, new_import)
        changes.append("import PyQt4 -> PyQt5")

    # 2. Eliminar bloque _fromUtf8
    match = FROMUTF8_BLOCK_RE.search(content)
    if match:
        content = content[:match.start()] + content[match.end():]
        changes.append("eliminado bloque _fromUtf8")

    # 3. Reemplazar bloque _translate
    match = TRANSLATE_BLOCK_RE.search(content)
    if match:
        replacement = "_translate = QtCore.QCoreApplication.translate\n"
        content = content[:match.start()] + replacement + content[match.end():]
        changes.append("simplificado bloque _translate")

    # 4. Reemplazar llamadas _fromUtf8("x") -> "x"
    count_fromutf8 = len(FROMUTF8_CALL_RE.findall(content))
    if count_fromutf8 > 0:
        content = FROMUTF8_CALL_RE.sub(r"\1", content)
        changes.append(f"_fromUtf8() eliminado ({count_fromutf8} llamadas)")

    # 5. Mover widgets de QtGui -> QtWidgets
    widget_count = 0
    for widget_name in WIDGETS_IN_QTWIDGETS:
        pattern = f"QtGui.{widget_name}"
        replacement = f"QtWidgets.{widget_name}"
        if pattern in content:
            n = content.count(pattern)
            content = content.replace(pattern, replacement)
            widget_count += n
    if widget_count > 0:
        changes.append(f"QtGui.QXxx -> QtWidgets.QXxx ({widget_count} reemplazos)")

    # 6. .setMargin(n) -> .setContentsMargins(n, n, n, n)
    margin_matches = SET_MARGIN_RE.findall(content)
    if margin_matches:
        content = SET_MARGIN_RE.sub(r".setContentsMargins(\1, \1, \1, \1)", content)
        changes.append(f".setMargin() -> .setContentsMargins() ({len(margin_matches)} casos)")

    # 7. Actualizar comentario del generador
    content = content.replace("PyQt4 UI code generator", "PyQt5 (migrado desde PyQt4)")

    return content, changes


def main():
    apply_mode = "--apply" in sys.argv
    target = os.path.normpath(TARGET_DIR)
    py_files = sorted(glob.glob(os.path.join(target, "*.py")))

    print(f"{'APLICANDO' if apply_mode else 'DIAGNÓSTICO'}: {len(py_files)} archivos en {target}\n")

    total_changes = 0
    files_changed = 0

    for filepath in py_files:
        filename = os.path.basename(filepath)
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()

        new_content, changes = migrate_content(content, filename)

        if changes:
            files_changed += 1
            total_changes += len(changes)
            print(f"  {filename}:")
            for c in changes:
                print(f"    - {c}")

            if apply_mode:
                with open(filepath, "w", encoding="utf-8") as f:
                    f.write(new_content)

    print(f"\n{'='*60}")
    print(f"Archivos con cambios: {files_changed}/{len(py_files)}")
    print(f"Total de transformaciones: {total_changes}")
    if not apply_mode:
        print("\nEjecutar con --apply para aplicar los cambios.")


if __name__ == "__main__":
    main()

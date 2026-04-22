import os
import subprocess
import logging

import braviz.utilities

__author__ = 'Diego'

log = logging.getLogger(__name__)


def update_guis():
    """
    Regenera los archivos Python de la GUI desde los .ui de Qt Designer
    usando pyuic5, y regenera resources_rc.py desde resources.qrc usando pyrcc5.

    Si pyuic5 o pyrcc5 no están en el PATH, imprime una advertencia pero no
    interrumpe la ejecución (los .py generados ya existen en el repositorio).
    """
    this_dir = os.path.dirname(__file__)
    qt_gui_dir = os.path.join(this_dir, 'qt_guis')

    # Compilar cada .ui → .py con pyuic5
    compiled = 0
    errors = 0
    for fname in os.listdir(qt_gui_dir):
        if not fname.endswith('.ui'):
            continue
        ui_path = os.path.join(qt_gui_dir, fname)
        py_path = os.path.join(qt_gui_dir, fname[:-3] + '.py')
        try:
            result = subprocess.call(
                ['pyuic5', '-o', py_path, ui_path],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            if result == 0:
                compiled += 1
            else:
                errors += 1
                log.warning("pyuic5 fallo para %s", fname)
        except OSError:
            log.warning("pyuic5 no encontrado en PATH, omitiendo compilacion de .ui")
            break

    if compiled:
        log.info("Compilados %d archivos .ui con pyuic5", compiled)

    # Compilar resources.qrc → resources_rc.py con pyrcc5
    try:
        with braviz.utilities.working_directory(qt_gui_dir):
            result = subprocess.call(
                ['pyrcc5', '-o', 'resources_rc.py', 'resources.qrc'],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            if result == 0:
                log.info("resources_rc.py regenerado con pyrcc5")
            else:
                log.warning("pyrcc5 fallo al regenerar resources_rc.py")
    except OSError:
        log.warning("pyrcc5 no encontrado en PATH, omitiendo generacion de resources_rc.py")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    update_guis()

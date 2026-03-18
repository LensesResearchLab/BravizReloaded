"""
app.py — Punto de entrada y wiring de Subject Overview modular.

Este módulo es el único lugar donde los tres componentes (Service, View,
Controller) se instancian y se conectan entre sí. El resto del código
solo conoce su propia capa.

Uso desde la línea de comandos:
    python -m braviz.applications.subject_overview.app [scenario] [broadcast] [receive] [subject]

Uso programático:
    from braviz.applications.subject_overview.app import run
    run(server_broadcast="tcp://...", server_receive="tcp://...", scenario=5)
"""

import logging
import sys

import vtk
import PyQt5.QtWidgets as QtWidgets
import PyQt5.QtCore as QtCore

from braviz.utilities import get_instance_id, configure_logger_from_conf
from braviz.interaction.connection import MessageClient

from .data_service import SubjectDataService
from .view import SubjectOverviewView
from .controller import SubjectOverviewController


def create_app(server_broadcast=None, server_receive=None,
               scenario=None, subject=None):
    """
    Instancia y conecta los tres componentes de Subject Overview.

    Args:
        server_broadcast (str): Dirección de broadcast del broker ZMQ.
        server_receive (str): Dirección de recepción del broker ZMQ.
        scenario (int): ID de escenario a cargar al inicio.
        subject: ID del sujeto a cargar al inicio.

    Returns:
        SubjectOverviewView: La ventana principal lista para mostrar.
    """
    log = logging.getLogger(__name__)
    uid = get_instance_id()

    # ── 1. Servicio de datos ─────────────────────────────────────────────────
    log.info("Inicializando SubjectDataService")
    service = SubjectDataService()

    # ── 2. Cliente de mensajes ZMQ (opcional) ────────────────────────────────
    messages_client = None
    if server_broadcast is not None or server_receive is not None:
        messages_client = MessageClient(server_broadcast, server_receive)
        log.info("MessageClient conectado")

    # ── 3. Vista ──────────────────────────────────────────────────────────────
    log.info("Inicializando SubjectOverviewView")
    view = SubjectOverviewView(
        data_service=service,
        messages_client=messages_client
    )

    # ── 4. Controlador ────────────────────────────────────────────────────────
    log.info("Inicializando SubjectOverviewController")
    controller = SubjectOverviewController(
        data_service=service,
        view=view,
        uid=uid,
        messages_client=messages_client
    )

    # ── 5. Conectar señales ZMQ entrantes → Controller ────────────────────────
    if messages_client is not None:
        messages_client.message_received.connect(controller.receive_message)

    # ── 6. Conectar View → Controller ─────────────────────────────────────────
    view.connect_controller(controller)

    # ── 7. Inicializar estado ─────────────────────────────────────────────────
    # Se difiere al event loop para que el widget VTK esté completamente
    # inicializado antes de cargar datos
    def deferred_init():
        controller.initialize(
            initial_subject=subject,
            initial_scenario=scenario
        )

    QtCore.QTimer.singleShot(0, deferred_init)

    return view


def run(server_broadcast=None, server_receive=None,
        scenario=None, subject=None):
    """
    Lanza la aplicación Subject Overview.

    Crea el QApplication, instancia la ventana y ejecuta el event loop.

    Args:
        server_broadcast (str): Dirección de broadcast del broker ZMQ.
        server_receive (str): Dirección de recepción del broker ZMQ.
        scenario (int): ID de escenario a cargar al inicio.
        subject: ID del sujeto a cargar al inicio.
    """
    log = logging.getLogger(__name__)

    vtk.vtkObject.GlobalWarningDisplayOff()

    app = QtWidgets.QApplication.instance()
    if app is None:
        app = QtWidgets.QApplication(sys.argv)

    main_window = create_app(
        server_broadcast=server_broadcast,
        server_receive=server_receive,
        scenario=scenario,
        subject=subject
    )

    main_window.show()
    main_window.start()

    log.info("Subject Overview iniciando event loop")
    try:
        app.exec_()
    except Exception as e:
        log.exception("Error en el event loop: %s", e)
        raise


if __name__ == "__main__":
    configure_logger_from_conf("subject_overview")
    log = logging.getLogger(__name__)
    log.info("Argumentos: %s", sys.argv)

    scenario = None
    server_broadcast = None
    server_receive = None
    subject = None

    if len(sys.argv) >= 2:
        maybe_scene = int(sys.argv[1])
        if maybe_scene > 0:
            scenario = maybe_scene
        if len(sys.argv) >= 3:
            server_broadcast = sys.argv[2]
        if len(sys.argv) >= 4:
            server_receive = sys.argv[3]
        if len(sys.argv) >= 5:
            subject = sys.argv[4]

    run(server_broadcast, server_receive, scenario, subject)

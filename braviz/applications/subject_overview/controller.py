"""
SubjectOverviewController — lógica de negocio de Subject Overview.

Coordina el SubjectDataService (datos) y la SubjectOverviewView (UI).
No hereda de ninguna clase Qt. Recibe referencias a Service y View
en el constructor (inyección de dependencias).

Responsabilidades:
- Gestionar el sujeto activo y la muestra de sujetos
- Orquestar el cambio de sujeto (datos + UI + VTK + ZMQ)
- Manejar los mensajes ZMQ entrantes
- Serializar/deserializar el estado completo (escenarios)
- Mantener el estado de freeze del sujeto
"""

import datetime
import logging
import os
import platform
import sys

from braviz.interaction.connection import create_log_message, create_ready_message


class SubjectOverviewController:
    """
    Controlador de Subject Overview.

    Recibe el servicio de datos y la vista como dependencias.
    La vista emite señales Qt; el controlador las recibe como slots
    y actualiza tanto el servicio como la vista.
    """

    def __init__(self, data_service, view, uid, messages_client=None):
        """
        Args:
            data_service (SubjectDataService): Servicio de acceso a datos.
            view (SubjectOverviewView): Vista Qt a controlar.
            uid (str): Identificador único de esta instancia (para ZMQ).
            messages_client: MessageClient ZMQ opcional para comunicación
                entre aplicaciones.
        """
        self._log = logging.getLogger(__name__)
        self._service = data_service
        self._view = view
        self._uid = uid
        self._messages_client = messages_client

        self._current_subject = None
        self._previous_subject = None
        self._frozen = False
        self._loading_scenario = False

        self._current_sample = []

    # ─────────────────────────────────────────────────────────────────────────
    # Inicialización
    # ─────────────────────────────────────────────────────────────────────────

    def initialize(self, initial_subject=None, initial_scenario=None):
        """
        Inicializa el estado del controlador después de que la UI esté lista.

        Args:
            initial_subject: Sujeto a cargar al inicio. Si None, usa el default.
            initial_scenario: ID de escenario a cargar al inicio.
        """
        subjects = self._service.get_subjects()
        self._current_sample = list(subjects)

        if initial_subject is not None:
            self._current_subject = initial_subject
        else:
            self._current_subject = self._service.get_default_subject()

        if initial_scenario is not None:
            state = self._service.load_scenario_data(initial_scenario)
            if state is not None:
                if initial_subject is not None:
                    state.setdefault("subject_state", {})["current_subject"] = initial_subject
                self.load_scenario(state)
        else:
            self.change_subject(self._current_subject, broadcast=False)

        if self._messages_client is not None:
            ready_msg = create_ready_message(self._uid)
            self._messages_client.send_message(ready_msg)

    # ─────────────────────────────────────────────────────────────────────────
    # Cambio de sujeto
    # ─────────────────────────────────────────────────────────────────────────

    def change_subject(self, new_subject, broadcast=True):
        """
        Cambia el sujeto activo.

        Orquesta: broadcast ZMQ → estado interno → actualización de View.

        Args:
            new_subject: ID del nuevo sujeto.
            broadcast (bool): Si True, notifica a otras apps por ZMQ.
        """
        if self._frozen:
            self._log.info("Sujeto congelado, ignorando cambio a %s", new_subject)
            return

        if new_subject is None:
            return

        new_subject = str(new_subject)

        if (self._messages_client is not None
                and new_subject != self._current_subject
                and broadcast):
            self._messages_client.send_message(
                {'type': 'subject', 'subject': new_subject}
            )

        if new_subject != self._current_subject:
            self._previous_subject = self._current_subject
            self._log.info("Cambiando sujeto a %s", new_subject)

        self._current_subject = new_subject

        comment = self._service.get_comment(new_subject)
        preserved_slice = self._view.get_image_slice_spin_value()
        try:
            vtk_viewer = self._view.get_vtk_viewer()
            if vtk_viewer is not None:
                vtk_viewer.change_subject(new_subject)
        except Exception as e:
            self._log.warning("Error al cambiar sujeto en VTK: %s", str(e))
            self._view.show_error("%s: %s" % (new_subject, str(e)))
        else:
            self._view.show_status("%s: ok" % new_subject, 5000)

        # Tras cargar datos en VTK: actualizar UI y conservar el slice del usuario.
        self._view.update_subject_display(
            new_subject, comment, preserved_slice=preserved_slice
        )

        if not self._loading_scenario:
            self._log_action("Changed subject to %s" % new_subject)

    def go_to_next_subject(self):
        """Avanza al siguiente sujeto en la muestra."""
        if not self._current_sample:
            return
        try:
            idx = self._current_sample.index(str(self._current_subject))
        except ValueError:
            idx = -1
        next_idx = (idx + 1) % len(self._current_sample)
        self.change_subject(self._current_sample[next_idx])

    def go_to_previous_subject(self):
        """Retrocede al sujeto anterior en la muestra."""
        if not self._current_sample:
            return
        try:
            idx = self._current_sample.index(str(self._current_subject))
        except ValueError:
            idx = 0
        prev_idx = (idx - 1 + len(self._current_sample)) % len(self._current_sample)
        self.change_subject(self._current_sample[prev_idx])

    def reload_last_subject(self):
        """Vuelve al sujeto anterior."""
        if self._previous_subject is not None:
            self.change_subject(self._previous_subject)

    def get_current_subject(self):
        """Devuelve el ID del sujeto actualmente activo."""
        return self._current_subject

    # ─────────────────────────────────────────────────────────────────────────
    # Freeze
    # ─────────────────────────────────────────────────────────────────────────

    def toggle_freeze(self, frozen):
        """
        Activa o desactiva el freeze del sujeto.

        Args:
            frozen (bool): True para congelar el sujeto activo.
        """
        self._frozen = frozen
        self._view.set_subject_navigation_enabled(not frozen)

    # ─────────────────────────────────────────────────────────────────────────
    # Muestra de sujetos
    # ─────────────────────────────────────────────────────────────────────────

    def update_sample(self, new_sample):
        """
        Actualiza la muestra activa de sujetos.

        Args:
            new_sample (list): Nueva lista de IDs de sujetos.
        """
        self._current_sample = [str(s) for s in new_sample]
        self._view.update_sample_display(self._current_sample)
        self._log.info("Muestra actualizada: %d sujetos", len(self._current_sample))

    # ─────────────────────────────────────────────────────────────────────────
    # Mensajería ZMQ
    # ─────────────────────────────────────────────────────────────────────────

    def receive_message(self, msg):
        """
        Procesa un mensaje entrante del broker ZMQ.

        Args:
            msg (dict): Mensaje con al menos la clave 'type'.
        """
        self._log.info("Mensaje recibido: %s", msg)
        msg_type = msg.get("type")

        if msg_type == "subject":
            subj = msg.get("subject")
            self.change_subject(subj, broadcast=False)

        elif msg_type == "sample":
            self._view.get_sample_manager().process_sample_message(msg)

        elif msg_type == "reload":
            if msg.get("target") == self._uid:
                scenario = msg.get("scenario")
                if scenario is not None:
                    self.load_scenario(scenario)

    # ─────────────────────────────────────────────────────────────────────────
    # Escenarios (estado completo de la aplicación)
    # ─────────────────────────────────────────────────────────────────────────

    def get_state_dict(self):
        """
        Serializa el estado completo de la aplicación en un dict.

        Recoge el estado de todos los paneles de la View y añade metadatos.

        Returns:
            dict: Estado serializable de la aplicación.
        """
        state = {}

        # Panel de sujeto
        state["subject_state"] = {
            "current_subject": int(self._current_subject) if self._current_subject else None,
            "model_columns": tuple(self._view.get_subjects_model_column_indexes()),
            "sample": self._current_sample,
        }

        # Panel de detalles
        state["details_state"] = {
            "detail_vars": tuple(self._view.get_detail_variables()),
        }

        # Panel de imagen
        state["image_state"] = self._view.get_image_state()

        # Panel de contornos fMRI
        state["contour_state"] = self._view.get_contour_state()

        # Panel de segmentación
        state["segmentation_state"] = self._view.get_segmentation_state()

        # Panel de tractografía
        state["tractography_state"] = self._view.get_tractography_state()

        # Panel de TRACULA
        state["tracula_state"] = self._view.get_tracula_state()

        # Panel de superficies
        state["surf_state"] = self._view.get_surfaces_state()

        # Panel de cámara
        state["camera_state"] = self._view.get_camera_state()

        # Panel de contexto
        state["context_state"] = self._view.get_context_state()

        # Metadatos
        state["meta"] = {
            "date": datetime.datetime.now().toordinal(),
            "exec": sys.argv,
            "machine": platform.node(),
            "application": "subject_overview",
        }

        return state

    def save_scenario_dialog(self):
        """Abre diálogo para guardar el escenario actual."""
        state = self.get_state_dict()
        self._view.show_save_scenario_dialog(state)

    def load_scenario_dialog(self):
        """Abre diálogo para cargar un escenario guardado."""
        self._view.show_load_scenario_dialog()

    def load_scenario(self, state):
        """
        Aplica un estado previamente serializado a la aplicación.

        Args:
            state (dict): Diccionario de estado (salida de get_state_dict).
        """
        if not state:
            return

        self._loading_scenario = True
        self._log.info("Cargando escenario")
        try:
            self._apply_scenario(state)
        except Exception as e:
            self._log.exception("Error al cargar escenario: %s", e)
            self._view.show_error("Error al cargar escenario: %s" % str(e))
        finally:
            self._loading_scenario = False
        self._log_action("Loaded scenario")

    def _apply_scenario(self, state):
        """
        Aplica cada sección del estado. Llamado por load_scenario.

        Args:
            state (dict): Estado serializado.
        """
        # Cámara — primero para que el espacio esté correcto
        camera_state = state.get("camera_state")
        if camera_state:
            self._view.apply_camera_state(camera_state)

        # Sujeto
        subject_state = state.get("subject_state")
        if subject_state:
            subject = subject_state.get("current_subject")
            if subject is not None:
                self.change_subject(subject, broadcast=False)
            model_cols = subject_state.get("model_columns")
            if model_cols is not None:
                self._view.set_subjects_model_columns(model_cols)
            sample = subject_state.get("sample")
            if sample is not None:
                self.update_sample(sample)

        # Detalles
        detail_state = state.get("details_state")
        if detail_state:
            self._view.apply_details_state(detail_state)

        # Imagen
        image_state = state.get("image_state")
        if image_state:
            self._view.apply_image_state(image_state)

        # Contornos fMRI
        contours_state = state.get("contour_state")
        if contours_state:
            self._view.apply_contour_state(contours_state)

        # Segmentación
        segmentation_state = state.get("segmentation_state")
        if segmentation_state:
            self._view.apply_segmentation_state(segmentation_state)

        # Tractografía
        tractography_state = state.get("tractography_state")
        if tractography_state:
            self._view.apply_tractography_state(tractography_state)

        # TRACULA
        tracula_state = state.get("tracula_state")
        if tracula_state:
            self._view.apply_tracula_state(tracula_state)

        # Superficies
        surface_state = state.get("surf_state")
        if surface_state:
            self._view.apply_surfaces_state(surface_state)

        # Contexto
        context_state = state.get("context_state")
        if context_state:
            self._view.apply_context_state(context_state)

    # ─────────────────────────────────────────────────────────────────────────
    # Comentarios
    # ─────────────────────────────────────────────────────────────────────────

    def save_current_comment(self):
        """Guarda el comentario actual del sujeto activo."""
        if self._current_subject is None:
            return
        comment = self._view.get_current_comment_text()
        success = self._service.save_comment(self._current_subject, comment)
        if success:
            self._view.show_status("Comentario guardado", 2000)
        else:
            self._view.show_error("No se pudo guardar el comentario")

    # ─────────────────────────────────────────────────────────────────────────
    # Logging de acciones
    # ─────────────────────────────────────────────────────────────────────────

    def _log_action(self, description):
        """
        Envía un mensaje de log de acción al broker ZMQ.
        No hace nada si no hay cliente de mensajes o si se está cargando
        un escenario (para evitar spam de logs durante la restauración).
        """
        if self._messages_client is None or self._loading_scenario:
            return
        state = self.get_state_dict()
        msg = create_log_message(description, state, "subject_overview", self._uid)
        self._messages_client.send_message(msg)

    def log_action(self, description):
        """Método público para que la View pueda loguear acciones."""
        self._log_action(description)

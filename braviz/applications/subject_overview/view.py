"""
SubjectOverviewView — interfaz gráfica pura de Subject Overview.

Extiende QMainWindow y es responsable únicamente de:
- Construir y conectar la UI (widgets Qt)
- Emitir señales Qt cuando el usuario interactúa
- Recibir actualizaciones del Controller y reflejarlas en pantalla
- NO acceder directamente a BravizAutoReader ni a la base de datos

La View NO conoce la lógica de negocio. Cuando el usuario hace clic en
"Next Subject", la View emite subject_next_requested y el Controller
decide qué sujeto cargar.
"""

import logging
import os

import PyQt5.QtWidgets as QtWidgets
import PyQt5.QtCore as QtCore
import PyQt5.QtGui as QtGui
from PyQt5.QtWidgets import QMainWindow
from PyQt5.QtCore import pyqtSignal

from braviz.visualization.simple_vtk import save_ren_win_picture
from braviz.interaction.qt_guis.subject_overview import Ui_subject_overview
from braviz.interaction.qt_models import (
    SubjectsTable, SubjectDetails, StructureTreeModel,
    SimpleCheckModel, BundlesSelectionList
)
from braviz.visualization.subject_viewer import QSubjectViewerWidget
from braviz.interaction.qt_dialogs import (
    GenericVariableSelectDialog, BundleSelectionDialog,
    SaveFibersBundleDialog, SaveScenarioDialog, LoadScenarioDialog
)
from braviz.interaction.qt_widgets import (
    ListValidator, ContextVariablesPanel,
    ImageComboBoxManager, ContrastComboManager
)
from braviz.interaction.sample_select import SampleManager
from braviz.readAndFilter.bundles_db import remove_bundle, get_bundle_name
import braviz


surfaces_scalars_dict = {
    0: "curv", 1: "avg_curv", 2: "thickness",
    3: "sulc", 4: "aparc", 5: "aparc.a2009s",
    7: "BA", 6: "aparc.DKTatlas40"
}


class SubjectOverviewView(QMainWindow):
    """
    Vista principal de Subject Overview.

    Emite señales Qt para comunicar acciones del usuario al Controller.
    No tiene acceso directo a datos: recibe todo lo que necesita mostrar
    a través de sus métodos públicos (update_*, apply_*, get_*).
    """

    # ── Señales emitidas hacia el Controller ──────────────────────────────────
    subject_next_requested = pyqtSignal()
    subject_prev_requested = pyqtSignal()
    subject_reload_requested = pyqtSignal()
    subject_id_entered = pyqtSignal(str)
    subject_selected_from_table = pyqtSignal(str)
    subject_freeze_toggled = pyqtSignal(bool)
    comment_save_requested = pyqtSignal()
    save_scenario_requested = pyqtSignal()
    load_scenario_requested = pyqtSignal()
    screenshot_requested = pyqtSignal()

    def __init__(self, data_service, messages_client=None, parent=None):
        """
        Args:
            data_service (SubjectDataService): Para inicializar modelos Qt
                que necesitan el reader (StructureTreeModel, ImageComboBoxManager).
            messages_client: MessageClient ZMQ opcional.
            parent: Widget padre Qt.
        """
        super().__init__(parent)
        self._log = logging.getLogger(__name__)
        self._service = data_service
        self._messages_client = messages_client
        self._controller = None

        reader = data_service.get_reader()
        default_vars = data_service.get_default_variables()

        self.vtk_widget = QSubjectViewerWidget(reader=reader, parent=self)
        self.vtk_viewer = self.vtk_widget.subject_viewer

        self.subjects_model = SubjectsTable(default_vars)
        self.subject_details_model = SubjectDetails(
            initial_vars=default_vars,
            initial_subject=data_service.get_default_subject()
        )
        self.structures_tree_model = StructureTreeModel(reader)
        self.fibers_list_model = BundlesSelectionList()

        tracula_index = data_service.get_tracula_index()
        self.tracula_model = SimpleCheckModel(tracula_index)

        self.current_fibers = None
        self._structures_color = None
        self.surfaces_state = {}

        self.__image_combo_manager = ImageComboBoxManager(reader, show_none=True)
        self.__image_contrast_manager = ContrastComboManager(reader)
        self.__contours_contrast_manager = ContrastComboManager(reader)

        self.__demo_timer = QtCore.QTimer()
        self.__demo_timer.timeout.connect(self.subject_next_requested)

        initial_sample = data_service.get_subjects()
        self.sample_manager = SampleManager(
            parent_application=self,
            application_name="Subject Overview",
            message_client=messages_client,
            initial_sample=initial_sample
        )
        self.sample_manager.sample_changed.connect(self._on_sample_changed)

        self.ui = None
        self.context_frame = None
        self._setup_gui()

    def connect_controller(self, controller):
        """
        Conecta el controlador a las señales de la View.

        Debe llamarse después de crear tanto la View como el Controller.

        Args:
            controller (SubjectOverviewController): El controlador a conectar.
        """
        self._controller = controller

        self.subject_next_requested.connect(controller.go_to_next_subject)
        self.subject_prev_requested.connect(controller.go_to_previous_subject)
        self.subject_reload_requested.connect(controller.reload_last_subject)
        self.subject_id_entered.connect(controller.change_subject)
        self.subject_freeze_toggled.connect(controller.toggle_freeze)
        self.comment_save_requested.connect(controller.save_current_comment)
        self.save_scenario_requested.connect(controller.save_scenario_dialog)
        self.load_scenario_requested.connect(controller.load_scenario_dialog)

    # ─────────────────────────────────────────────────────────────────────────
    # Construcción de la UI
    # ─────────────────────────────────────────────────────────────────────────

    def _setup_gui(self):
        """Construye la UI y conecta todas las señales internas."""
        self.ui = Ui_subject_overview()
        self.ui.setupUi(self)

        # ── Controles de vista ────────────────────────────────────────────────
        self.ui.camera_pos.activated.connect(self._on_camera_position_changed)
        self.ui.space_combo.activated.connect(self._on_space_changed)
        self.ui.space_combo.setCurrentIndex(1)

        # ── Controles rápidos de sujeto ───────────────────────────────────────
        self.ui.subject_id.editingFinished.connect(self._on_subject_id_entered)
        self.ui.next_subject.clicked.connect(self.subject_next_requested)
        self.ui.previus_subject.clicked.connect(self.subject_prev_requested)
        self.ui.freeze_subject.toggled.connect(self.subject_freeze_toggled)
        self.ui.reload_last_subject.clicked.connect(self.subject_reload_requested)

        # ── Tabla de sujetos ──────────────────────────────────────────────────
        self.ui.subjects_table.setModel(self.subjects_model)
        self.ui.select_subject_table_vars.clicked.connect(
            self._on_launch_subject_variable_dialog)
        self.ui.subjects_table.activated.connect(self._on_subject_selected_from_table)
        self.ui.modify_sample_button.clicked.connect(self.sample_manager.modify_sample)

        # ── Tabla de detalles ─────────────────────────────────────────────────
        self.ui.subject_details_table.setModel(self.subject_details_model)
        self.ui.select_details_button.clicked.connect(
            self._on_launch_details_variable_dialog)
        self.ui.comments_save.clicked.connect(self.comment_save_requested)

        # ── Imagen ────────────────────────────────────────────────────────────
        self.__image_combo_manager.setup(self.ui.image_mod_combo)
        self.__image_combo_manager.image_changed.connect(self._on_image_modality_changed)
        self.__image_contrast_manager.setup(self.ui.contrast_combo)
        self.__image_contrast_manager.contrast_changed.connect(self._on_image_contrast_changed)

        self.ui.image_orientation.activated.connect(self._on_image_orientation_changed)
        self.vtk_widget.slice_changed.connect(self.ui.slice_slider.setValue)
        self.ui.slice_slider.valueChanged.connect(self.vtk_viewer.image.set_image_slice)
        self.vtk_widget.image_window_changed.connect(self.ui.image_window.setValue)
        self.vtk_widget.image_level_changed.connect(self.ui.image_level.setValue)
        self.ui.image_window.valueChanged.connect(self.vtk_viewer.image.set_image_window)
        self.ui.image_level.valueChanged.connect(self.vtk_viewer.image.set_image_level)
        self.ui.reset_window_level.clicked.connect(self.vtk_viewer.image.reset_window_level)

        # ── Contornos fMRI ────────────────────────────────────────────────────
        available_paradigms = self._service.get_available_fmri_paradigms()
        self.ui.fmri_paradigm_combo.clear()
        for p in available_paradigms:
            self.ui.fmri_paradigm_combo.addItem(p.title())
        self.ui.fmri_paradigm_combo.activated.connect(self._on_fmri_paradigm_changed)
        self.__contours_contrast_manager.setup(self.ui.fmri_contrast_combo)
        self.__contours_contrast_manager.contrast_changed.connect(self._on_fmri_contrast_changed)
        self.ui.fmri_show_contours_check.clicked.connect(self._on_fmri_contours_update)
        self.ui.fmri_show_contours_value.valueChanged.connect(self._on_fmri_contours_update)

        # ── Segmentación ──────────────────────────────────────────────────────
        self.ui.structures_tree.setModel(self.structures_tree_model)
        self.structures_tree_model.selection_changed.connect(self._on_structures_changed)
        self.ui.struct_opacity_slider.valueChanged.connect(
            self.vtk_viewer.models.set_opacity)
        self.ui.left_right_radio.toggled.connect(self._on_laterality_changed)
        self.ui.struct_color_combo.currentIndexChanged.connect(self._on_struct_color_changed)
        self.ui.struct_scalar_combo.currentIndexChanged.connect(self._on_segmentation_scalar_changed)
        self.ui.export_segmentation_to_db.clicked.connect(self._on_export_segmentation)

        # ── Tractografía ──────────────────────────────────────────────────────
        self.ui.fibers_from_segments_box.currentIndexChanged.connect(
            self._on_fibers_from_segment_changed)
        self.ui.tracto_color_combo.currentIndexChanged.connect(self._on_tractography_color_changed)
        self.ui.show_color_bar_check.toggled.connect(self._on_tractography_color_bar_toggled)
        self.ui.bundles_list.setModel(self.fibers_list_model)
        self.ui.refresh_bundles_button.clicked.connect(self.fibers_list_model.refresh_model)
        self.ui.save_bundle_button.clicked.connect(self._on_save_fibers_bundle)
        self.ui.fibers_opacity.valueChanged.connect(self._on_tractography_opacity_changed)
        self.ui.bundles_list.activated.connect(self._on_bundle_selected)
        self.ui.bundles_list.clicked.connect(self._on_bundle_selected)
        self.ui.fibers_scalar_combo.currentIndexChanged.connect(self._on_fiber_scalar_changed)
        self.ui.export_fiber_scalars_to_db.clicked.connect(self._on_export_fiber_scalars)
        self.ui.bundles_list.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.ui.bundles_list.customContextMenuRequested.connect(self._on_fibers_context_menu)
        self.fibers_list_model.dataChanged.connect(self._on_displayed_bundles_changed)

        # ── TRACULA ───────────────────────────────────────────────────────────
        self.ui.tracula_list.setModel(self.tracula_model)
        self.tracula_model.dataChanged.connect(self._on_tracula_changed)
        self.ui.tracula_opac.valueChanged.connect(self.vtk_viewer.tracula.set_opacity)

        # ── Superficies ───────────────────────────────────────────────────────
        self.ui.surface_left_check.toggled.connect(self._on_surfaces_changed)
        self.ui.surface_right_check.toggled.connect(self._on_surfaces_changed)
        self.ui.surface_select_combo.currentIndexChanged.connect(self._on_surfaces_changed)
        self.ui.surface_scalars_combo.currentIndexChanged.connect(self._on_surfaces_changed)
        self.ui.surface_color_bar_check.toggled.connect(self._on_surfaces_changed)
        self.ui.surf_opacity_slider.valueChanged.connect(self._on_surfaces_changed)

        # ── Frame VTK ─────────────────────────────────────────────────────────
        vtk_layout = QtWidgets.QVBoxLayout()
        vtk_layout.addWidget(self.vtk_widget)
        self.ui.vtk_frame.setLayout(vtk_layout)
        vtk_layout.setContentsMargins(0, 0, 0, 0)

        # ── Panel de contexto ─────────────────────────────────────────────────
        initial_vars = self._service.get_default_variables()
        self.context_frame = ContextVariablesPanel(
            self.ui.splitter_2, "Context",
            app=self,
            initial_variable_idxs=initial_vars
        )

        # ── Menú ──────────────────────────────────────────────────────────────
        self.ui.actionSave_scenario.triggered.connect(self.save_scenario_requested)
        self.ui.actionLoad_scenario.triggered.connect(self.load_scenario_requested)
        self.ui.actionAuto_loop.toggled.connect(self._on_demo_mode_toggled)
        self.ui.actionTake_screenshot.triggered.connect(self._on_take_screenshot)
        self.setFocusPolicy(QtCore.Qt.ClickFocus)
        self.ui.actionLoad_sample.triggered.connect(self.sample_manager.load_sample)
        self.ui.actionModify_sample.triggered.connect(self.sample_manager.modify_sample)
        self.ui.actionSend_sample.triggered.connect(self.sample_manager.send_sample)
        self.sample_manager.configure_sample_policy_menu(self.ui.menuAccept_sample)

    # ─────────────────────────────────────────────────────────────────────────
    # API pública: actualizaciones enviadas desde el Controller
    # ─────────────────────────────────────────────────────────────────────────

    def get_image_slice_spin_value(self):
        """Valor actual del spin de slice (antes de que VTK lo sobrescriba por señales)."""
        return int(self.ui.slice_spin.value())

    def update_subject_display(self, subject_id, comment="", preserved_slice=None):
        """
        Actualiza todos los widgets que muestran el sujeto activo.

        Args:
            subject_id: ID del nuevo sujeto.
            comment (str): Comentario actual del sujeto.
            preserved_slice: índice de slice a conservar tras cargar VTK (p. ej. antes de change_subject).
        """
        self.ui.subject_id.setText(str(subject_id))
        self.ui.subject_id2.setText(str(subject_id))
        self.subjects_model.highlighted_subject = int(subject_id)
        self.subject_details_model.change_subject(subject_id)
        if len(comment) == 0:
            self.ui.comments_box.clear()
        else:
            self.ui.comments_box.setPlainText(comment)
        self._refresh_image_controls_after_vtk_image_change(
            slice_from_vtk=False, preserve_slice_override=preserved_slice
        )

    def update_sample_display(self, sample):
        """
        Actualiza los widgets relacionados con la muestra activa.

        Args:
            sample (list): Nueva lista de IDs de sujetos.
        """
        str_sample = [str(s) for s in sample]
        completer = QtWidgets.QCompleter(str_sample)
        self.ui.subject_id.setCompleter(completer)
        validator = ListValidator(str_sample)
        self.ui.subject_id.setValidator(validator)
        self.subjects_model.set_sample(sample)
        if self.context_frame:
            self.context_frame.set_sample(sample)

    def show_error(self, message):
        """Muestra un mensaje de error en la barra de estado."""
        self._log.warning(message)
        self.statusBar().showMessage(str(message), 5000)

    def show_status(self, message, timeout_ms=0):
        """Muestra un mensaje en la barra de estado."""
        self.statusBar().showMessage(message, timeout_ms)

    def set_subject_navigation_enabled(self, enabled):
        """Habilita o deshabilita los controles de navegación de sujetos."""
        self.ui.subject_id.setEnabled(enabled)
        self.ui.next_subject.setEnabled(enabled)
        self.ui.previus_subject.setEnabled(enabled)

    def get_vtk_viewer(self):
        """Devuelve el SubjectViewer subyacente para que el Controller lo use."""
        return self.vtk_viewer

    def get_sample_manager(self):
        """Devuelve el SampleManager para que el Controller lo use."""
        return self.sample_manager

    def get_current_comment_text(self):
        """Devuelve el texto del comentario actual en el widget."""
        return str(self.ui.comments_box.toPlainText())

    # ─────────────────────────────────────────────────────────────────────────
    # API pública: getters de estado de paneles (para get_state_dict)
    # ─────────────────────────────────────────────────────────────────────────

    def get_subjects_model_column_indexes(self):
        return tuple(self.subjects_model.get_current_column_indexes())

    def get_detail_variables(self):
        return tuple(self.subject_details_model.get_current_variables())

    def get_image_state(self):
        image_class, image_name = self.__image_combo_manager.current_class_and_name
        contrast = None
        if image_class == "FMRI":
            contrast = self.__image_contrast_manager.get_previous_contrast(image_name)
        return {
            "image_class": image_class,
            "image_name": image_name,
            "contrast": contrast,
            "orientation": str(self.ui.image_orientation.currentText()),
            "window": float(self.ui.image_window.value()),
            "level": float(self.ui.image_level.value()),
            "slice": float(self.ui.slice_spin.value()),
        }

    def get_contour_state(self):
        pdgm = str(self.ui.fmri_paradigm_combo.currentText())
        return {
            "pdgm": pdgm,
            "ctrst": self.__contours_contrast_manager.get_previous_contrast(pdgm),
            "visible": self.ui.fmri_show_contours_check.isChecked(),
            "value": self.ui.fmri_show_contours_value.value(),
        }

    def get_segmentation_state(self):
        return {
            "left_right": self.ui.left_right_radio.isChecked(),
            "selected_structs": tuple(self.structures_tree_model.get_selected_structures()),
            "color": self._structures_color,
            "opacity": float(self.vtk_viewer.models.get_opacity()),
            "scalar": str(self.ui.struct_scalar_combo.currentText()),
        }

    def get_tractography_state(self):
        selected_bundles = tuple(self.fibers_list_model.get_selected())
        current_fibers = self.current_fibers
        if current_fibers not in selected_bundles + (None, "<From Segmentation>"):
            current_fibers = None
        return {
            "bundles": selected_bundles,
            "from_segment": str(self.ui.fibers_from_segments_box.currentText()),
            "color": str(self.ui.tracto_color_combo.currentText()),
            "visible_color_bar": self.vtk_viewer.tractography.get_show_color_bar(),
            "opacity": float(self.ui.fibers_opacity.value()),
            "scalar": str(self.ui.fibers_scalar_combo.currentText()),
            "active_bundle": current_fibers,
        }

    def get_tracula_state(self):
        return {
            "bundles": self.vtk_viewer.tracula.active_bundles,
            "opacity": self.ui.tracula_opac.value(),
        }

    def get_surfaces_state(self):
        self._collect_surfaces_state()
        return self.surfaces_state.copy()

    def get_camera_state(self):
        return {
            "space": str(self.ui.space_combo.currentText()),
            "cam_params": self.vtk_viewer.get_camera_parameters(),
        }

    def get_context_state(self):
        return {
            "variables": tuple(self.context_frame.get_variables()),
            "editable": tuple(self.context_frame.get_editables()),
        }

    # ─────────────────────────────────────────────────────────────────────────
    # API pública: setters de estado de paneles (para apply_scenario)
    # ─────────────────────────────────────────────────────────────────────────

    def set_subjects_model_columns(self, col_indices):
        self.subjects_model.set_var_columns(col_indices)

    def apply_camera_state(self, camera_state):
        space = camera_state.get("space")
        if space:
            idx = self.ui.space_combo.findText(space)
            self.ui.space_combo.setCurrentIndex(idx)
            self._on_space_changed()
        cam = camera_state.get("cam_params")
        if cam:
            fp, pos, vu = cam
            self.vtk_viewer.set_camera(fp, pos, vu)

    def apply_details_state(self, detail_state):
        vars_list = detail_state.get("detail_vars")
        if vars_list:
            self.subject_details_model.set_variables(vars_list)

    def apply_image_state(self, image_state):
        image_class = image_state.get("image_class")
        if image_class is None:
            mod = image_state.get("modality")
            image_name = str(mod).upper() if mod else None
            image_class = None
            if image_name:
                for t in ("IMAGE", "LABEL", "FMRI"):
                    reader = self._service.get_reader()
                    if image_name in reader.get(t, None, index=True):
                        image_class = t
                        break
                if image_name == "DTI":
                    image_class = "DTI"
        else:
            image_name = image_state.get("image_name")

        if image_class and image_name:
            self.__image_combo_manager.set_image(image_class, image_name)
        cont = image_state.get("contrast", 1)
        self.__image_contrast_manager.set_contrast(cont)

        orient = image_state.get("orientation")
        if orient:
            ix = self.ui.image_orientation.findText(orient)
            self.ui.image_orientation.setCurrentIndex(ix)
            self._on_image_orientation_changed()
        window = image_state.get("window")
        if window is not None:
            self.ui.image_window.setValue(window)
        level = image_state.get("level")
        if level is not None:
            self.ui.image_level.setValue(level)
        slc = image_state.get("slice")
        if slc is not None:
            self.ui.slice_spin.setValue(slc)

    def apply_contour_state(self, contours_state):
        try:
            pdgm = contours_state["pdgm"]
            ctrst = contours_state["ctrst"]
            vis = contours_state["visible"]
            val = contours_state["value"]
        except KeyError:
            self._log.error("Datos de contorno incompletos: %s", contours_state)
            return
        idx = self.ui.fmri_paradigm_combo.findText(pdgm)
        self.ui.fmri_paradigm_combo.setCurrentIndex(idx)
        if ctrst is not None:
            self.__contours_contrast_manager.set_contrast(ctrst)
        self.ui.fmri_show_contours_check.setChecked(vis)
        self.ui.fmri_show_contours_value.setValue(val)
        self._on_fmri_paradigm_changed()

    def apply_segmentation_state(self, segmentation_state):
        left_right = segmentation_state.get("left_right")
        if left_right is not None:
            self.ui.left_right_radio.setChecked(left_right)
            self.ui.dom_nondom_radio.setChecked(not left_right)
        color = segmentation_state.get("color", False)
        if color is not False:
            self._structures_color = color
            if color is not None:
                if self.ui.struct_color_combo.count() < 3:
                    self.ui.struct_color_combo.addItem("Custom")
                self.ui.struct_color_combo.setCurrentIndex(2)
                self.vtk_viewer.models.set_color(color)
            else:
                self.ui.struct_color_combo.setCurrentIndex(0)
                if self.ui.struct_color_combo.count() == 3:
                    self.ui.struct_color_combo.removeItem(2)
        opac = segmentation_state.get("opacity")
        if opac is not None:
            self.ui.struct_opacity_slider.setValue(opac)
        scal = segmentation_state.get("scalar")
        if scal:
            ix = self.ui.struct_scalar_combo.findText(scal)
            self.ui.struct_scalar_combo.setCurrentIndex(ix)
        selected_structs = segmentation_state.get("selected_structs")
        if selected_structs:
            self.structures_tree_model.set_selected_structures(selected_structs)

    def apply_tractography_state(self, tractography_state):
        bundles = tractography_state.get("bundles")
        if bundles:
            self.fibers_list_model.select_many_ids(bundles)
            try:
                self.vtk_viewer.tractography.set_active_db_tracts(bundles)
            except Exception as e:
                self._log.exception("Error al cargar bundles: %s", e)
        from_segment = tractography_state.get("from_segment")
        if from_segment:
            idx = self.ui.fibers_from_segments_box.findText(from_segment)
            self.ui.fibers_from_segments_box.setCurrentIndex(idx)
        color = tractography_state.get("color")
        if color:
            idx = self.ui.tracto_color_combo.findText(color)
            self.ui.tracto_color_combo.setCurrentIndex(idx)
        visible_color_bar = tractography_state.get("visible_color_bar")
        if visible_color_bar is not None:
            self.vtk_viewer.tractography.set_show_color_bar(visible_color_bar)
        opac = tractography_state.get("opacity")
        if opac is not None:
            self.ui.fibers_opacity.setValue(opac)
        scal = tractography_state.get("scalar")
        if scal:
            idx = self.ui.fibers_scalar_combo.findText(scal)
            self.ui.fibers_scalar_combo.setCurrentIndex(idx)
        current = tractography_state.get("active_bundle", False)
        if current is not False and current is not None:
            self.current_fibers = current
            try:
                if isinstance(current, str):
                    self.ui.current_bundle_tag.setText(current)
                else:
                    name = get_bundle_name(current)
                    self.ui.current_bundle_tag.setText(name)
            except Exception as e:
                self._log.exception("Error al obtener nombre de bundle: %s", e)

    def apply_tracula_state(self, tracula_state):
        bundles = tracula_state.get("bundles", [])
        opac = tracula_state.get("opacity", 100)
        self.tracula_model.set_selection(bundles)
        self.ui.tracula_opac.setValue(opac)
        self.vtk_viewer.tracula.set_opacity(opac)

    def apply_surfaces_state(self, surface_state):
        try:
            self.ui.surface_left_check.setChecked(surface_state["left"])
            self.ui.surface_right_check.setChecked(surface_state["right"])
            idx = self.ui.surface_select_combo.findText(surface_state["surf"])
            self.ui.surface_select_combo.setCurrentIndex(idx)
            self.ui.surface_scalars_combo.setCurrentIndex(surface_state["scalar_idx"])
            self.ui.surface_color_bar_check.setChecked(surface_state["color_bar"])
            self.ui.surf_opacity_slider.setValue(surface_state["opacity"])
            self.surfaces_state = dict(surface_state)
            self._apply_surfaces()
        except KeyError as e:
            self._log.warning("Estado de superficies incompleto: %s", e)

    def apply_context_state(self, context_state):
        variables = context_state.get("variables")
        if variables:
            editables = context_state.get("editable")
            editables_dict = dict(editables) if editables else None
            self.context_frame.set_variables(variables, editables_dict)

    def show_save_scenario_dialog(self, state_dict):
        """Abre el diálogo de guardado de escenario."""
        meta = state_dict.get("meta", {})
        app_name = meta.get("application", "subject_overview")
        params = {}
        dialog = SaveScenarioDialog(app_name, state_dict, params)
        res = dialog.exec_()
        if res == QtWidgets.QDialog.Accepted:
            scn_id = params.get("scn_id")
            if scn_id is not None:
                self._save_screenshot(scn_id)

    def show_load_scenario_dialog(self):
        """Abre el diálogo de carga de escenario."""
        wanted_state = {}
        my_name = "subject_overview"
        dialog = LoadScenarioDialog(my_name, wanted_state)
        dialog.exec_()
        if wanted_state and self._controller:
            self._controller.load_scenario(wanted_state)

    # ─────────────────────────────────────────────────────────────────────────
    # Handlers internos de la UI (señales Qt → Controller o lógica local)
    # ─────────────────────────────────────────────────────────────────────────

    def keyPressEvent(self, event):
        key = event.key()
        if key == QtCore.Qt.Key_Right:
            self.subject_next_requested.emit()
        elif key == QtCore.Qt.Key_Left:
            self.subject_prev_requested.emit()
        else:
            super().keyPressEvent(event)

    def _on_subject_id_entered(self):
        text = self.ui.subject_id.text()
        if text:
            self.subject_id_entered.emit(text)

    def _on_subject_selected_from_table(self, index):
        subj_code_index = self.subjects_model.index(index.row(), 0)
        subject = self.subjects_model.data(subj_code_index, QtCore.Qt.DisplayRole)
        if subject and self._controller:
            self._controller.change_subject(subject)

    def _on_sample_changed(self, _):
        if self._controller:
            self._controller.update_sample(self.sample_manager.current_sample)

    def _on_camera_position_changed(self):
        if self.ui.camera_pos.currentIndex() == 0:
            return
        selection = str(self.ui.camera_pos.currentText())
        camera_pos_dict = {
            "Default": 0, "Left": 1, "Right": 2,
            "Front": 3, "Back": 4, "Top": 5, "Bottom": 6
        }
        self.vtk_viewer.reset_camera(camera_pos_dict.get(selection, 0))
        self.ui.camera_pos.setCurrentIndex(0)

    def _on_space_changed(self):
        new_space = str(self.ui.space_combo.currentText())
        saved_slice = self.get_image_slice_spin_value()
        self.vtk_viewer.change_current_space(new_space)
        self._refresh_image_controls_after_vtk_image_change(
            slice_from_vtk=False, preserve_slice_override=saved_slice
        )
        if self._controller:
            self._controller.log_action("Changed coordinates to %s" % new_space)

    def _refresh_image_controls_after_vtk_image_change(
            self, slice_from_vtk=False, preserve_slice_override=None):
        """
        Actualiza ventana/nivel desde VTK y el rango del slice.

        Si slice_from_vtk es False (caso habitual), el índice de slice se
        mantiene: use preserve_slice_override si VTK ya movió el spin vía
        slice_changed; si es None, se lee el spin.

        Solo start() usa slice_from_vtk=True para alinear la primera carga con VTK.
        """
        img = self.vtk_viewer.image
        n = img.get_number_of_image_slices()
        self.ui.slice_slider.setMaximum(n)
        self.ui.slice_spin.setMaximum(n)
        if slice_from_vtk:
            target = int(img.get_current_image_slice())
        elif preserve_slice_override is not None:
            target = int(preserve_slice_override)
            if n > 0:
                mn = self.ui.slice_spin.minimum()
                mx = self.ui.slice_spin.maximum()
                target = max(mn, min(target, mx))
            else:
                target = 0
        else:
            target = int(self.ui.slice_spin.value())
            if n > 0:
                mn = self.ui.slice_spin.minimum()
                mx = self.ui.slice_spin.maximum()
                target = max(mn, min(target, mx))
            else:
                target = 0
        self.ui.slice_slider.blockSignals(True)
        self.ui.slice_spin.blockSignals(True)
        self.ui.slice_spin.setValue(target)
        self.ui.slice_slider.setValue(target)
        self.ui.slice_spin.blockSignals(False)
        self.ui.slice_slider.blockSignals(False)
        if n > 0:
            img.set_image_slice(target)
        self.ui.image_level.setValue(img.get_current_image_level())
        self.ui.image_window.setValue(img.get_current_image_window())

    def _on_image_modality_changed(self, class_and_name):
        image_class, image_name = class_and_name
        saved_slice = self.get_image_slice_spin_value()
        if image_class is None:
            self.vtk_viewer.image.hide_image()
            for w in [self.ui.image_orientation, self.ui.image_window,
                      self.ui.image_level, self.ui.reset_window_level,
                      self.ui.slice_spin, self.ui.slice_slider]:
                w.setEnabled(False)
            self._refresh_image_controls_after_vtk_image_change(
                slice_from_vtk=False, preserve_slice_override=saved_slice
            )
            return
        try:
            if image_class == "FMRI":
                current_subject = self._controller.get_current_subject() if self._controller else None
                self.__image_contrast_manager.change_paradigm(current_subject, image_name)
                contrast = self.__image_contrast_manager.get_previous_contrast(image_name)
            else:
                self.__image_contrast_manager.change_paradigm(
                    self._controller.get_current_subject() if self._controller else None, None)
                contrast = None
            self.vtk_viewer.image.change_image_modality(image_class, image_name, contrast=contrast)
            self.vtk_viewer.image.show_image()
        except Exception as e:
            self.show_error(str(e))

        for w in [self.ui.image_orientation, self.ui.slice_spin, self.ui.slice_slider]:
            w.setEnabled(True)
        self._refresh_image_controls_after_vtk_image_change(
            slice_from_vtk=False, preserve_slice_override=saved_slice
        )
        window_level_control = image_class == "IMAGE"
        for w in [self.ui.image_window, self.ui.image_level, self.ui.reset_window_level]:
            w.setEnabled(window_level_control)

    def _on_image_contrast_changed(self, contrast):
        image_class, image_name = self.__image_combo_manager.current_class_and_name
        saved_slice = self.get_image_slice_spin_value()
        self.vtk_viewer.image.change_image_modality(image_class, image_name, contrast=contrast)
        self._refresh_image_controls_after_vtk_image_change(
            slice_from_vtk=False, preserve_slice_override=saved_slice
        )

    def _on_image_orientation_changed(self):
        orientation_dict = {"Axial": 2, "Coronal": 1, "Sagital": 0}
        selection = str(self.ui.image_orientation.currentText())
        saved_slice = self.get_image_slice_spin_value()
        self.vtk_viewer.image.change_image_orientation(orientation_dict[selection])
        self._refresh_image_controls_after_vtk_image_change(
            slice_from_vtk=False, preserve_slice_override=saved_slice
        )

    def _on_fmri_paradigm_changed(self):
        pdgm = str(self.ui.fmri_paradigm_combo.currentText())
        current_subject = self._controller.get_current_subject() if self._controller else None
        self.__contours_contrast_manager.change_paradigm(current_subject, pdgm)
        self._on_fmri_contrast_changed()

    def _on_fmri_contrast_changed(self, contrast=None):
        pdgm = str(self.ui.fmri_paradigm_combo.currentText())
        if contrast is None:
            contrast = self.__contours_contrast_manager.get_previous_contrast(pdgm)
        self.vtk_viewer.set_fmri_contours_image(pdgm, contrast)
        self._on_fmri_contours_update()

    def _on_fmri_contours_update(self, dummy=None):
        visible = self.ui.fmri_show_contours_check.isChecked()
        self.vtk_viewer.set_contours_visibility(visible)
        if visible:
            value = self.ui.fmri_show_contours_value.value()
            self.vtk_viewer.contours.set_value(value)

    def _on_structures_changed(self):
        selected = self.structures_tree_model.get_selected_structures()
        self.vtk_viewer.models.set_models(selected)
        self._on_segmentation_scalar_changed()
        self._on_fibers_from_segment_changed(self.ui.fibers_from_segments_box.currentIndex())

    def _on_laterality_changed(self):
        left_right = self.ui.left_right_radio.isChecked()
        current_subject = self._controller.get_current_subject() if self._controller else None
        self.structures_tree_model.reload_hierarchy(
            dominant=not left_right, subj=current_subject)
        self.vtk_viewer.models.set_models(
            self.structures_tree_model.get_selected_structures())

    def _on_struct_color_changed(self, index):
        if index == 1:
            color_dialog = QtWidgets.QColorDialog()
            res = color_dialog.getColor()
            new_color = res.getRgb()[:3]
            new_float_color = [x / 255 for x in new_color]
            self.vtk_viewer.models.set_color(new_float_color)
            self._structures_color = new_float_color
            if self.ui.struct_color_combo.count() < 3:
                self.ui.struct_color_combo.addItem("Custom")
            self.ui.struct_color_combo.setCurrentIndex(2)
        elif index == 0:
            self.vtk_viewer.models.set_color(None)
            self._structures_color = None
            if self.ui.struct_color_combo.count() == 3:
                self.ui.struct_color_combo.removeItem(2)

    def _on_segmentation_scalar_changed(self, scalar_index=None):
        import numpy as np
        metrics_dict = {
            "Volume": ("volume", "mm^3"),
            "Area": ("area", "mm^2"),
            "FA inside": ("fa_inside", ""),
            "MD inside": ("md_inside", ""),
        }
        if scalar_index is None:
            scalar_index = self.ui.struct_scalar_combo.currentIndex()
        scalar_text = str(self.ui.struct_scalar_combo.itemText(scalar_index))
        metric_params = metrics_dict.get(scalar_text)
        if metric_params is None:
            self.ui.struct_scalar_value.clear()
            return
        metric_code, units = metric_params
        try:
            new_value = self.vtk_viewer.models.get_scalar_metrics(metric_code)
        except Exception:
            new_value = float("nan")
        if np.isnan(new_value):
            self.ui.struct_scalar_value.clear()
        else:
            self.ui.struct_scalar_value.setText("{:,g} {}".format(new_value, units))

    def _on_export_segmentation(self):
        if self._controller:
            self._controller.log_action("Export segmentation scalars to DB")

    def _on_fibers_from_segment_changed(self, index):
        if index == 0:
            self.vtk_viewer.tractography.hide_checkpoints_bundle()
            self.fibers_list_model.set_show_special(False)
            self.ui.save_bundle_button.setEnabled(False)
        else:
            checkpoints = self.structures_tree_model.get_selected_structures()
            self.fibers_list_model.set_show_special(True)
            through_all = (index == 2)
            self.ui.save_bundle_button.setEnabled(True)
            try:
                self.vtk_viewer.tractography.set_bundle_from_checkpoints(
                    checkpoints, through_all)
            except Exception as e:
                self.show_error(str(e))
        self._on_bundle_selected()

    def _on_tractography_color_changed(self, index):
        color_codes = {
            0: "orient", 1: "fa_p", 2: "fa_l",
            3: "md_p", 4: "md_l", 5: "length",
            6: "rand", 7: "bundle"
        }
        color_text = color_codes.get(index)
        if color_text:
            self.vtk_viewer.tractography.change_color(color_text)

    def _on_tractography_color_bar_toggled(self, value):
        if isinstance(value, bool):
            self.vtk_viewer.tractography.set_show_color_bar(value)
        else:
            self.vtk_viewer.tractography.set_show_color_bar(
                value == QtCore.Qt.Checked)

    def _on_tractography_opacity_changed(self, value):
        self.vtk_viewer.tractography.set_opacity(value / 100)

    def _on_bundle_selected(self, index=None):
        self.ui.export_fiber_scalars_to_db.setEnabled(True)
        if index is None:
            if (self.current_fibers is None
                    and self.ui.fibers_from_segments_box.currentIndex() > 0):
                self.current_fibers = "<From Segmentation>"
                self.ui.current_bundle_tag.setText("<From Segmentation>")
            else:
                self.current_fibers = None
                self.ui.current_bundle_tag.setText("<No active bundle>")
                self.ui.export_fiber_scalars_to_db.setEnabled(False)
        else:
            name = self.fibers_list_model.data(index, QtCore.Qt.DisplayRole)
            self.ui.current_bundle_tag.setText(name)
            bid = self.fibers_list_model.data(index, QtCore.Qt.UserRole)
            if bid is None:
                self.ui.current_bundle_tag.setText("<From Segmentation>")
                self.current_fibers = "<From Segmentation>"
            else:
                self.current_fibers = bid

    _fiber_metrics_dict = {
        "Count": "number",
        "Mean L": "mean_length",
        "Mean FA": "mean_fa",
        "Mean MD": "mean_md",
    }

    def _on_fiber_scalar_changed(self, index=None):
        import numpy as np
        if index is None:
            index = self.ui.fibers_scalar_combo.currentIndex()
        text = str(self.ui.fibers_scalar_combo.itemText(index))
        metric = self._fiber_metrics_dict.get(text)
        if metric is None:
            self.ui.fibers_scalar_value.clear()
            return
        try:
            if self.current_fibers is None:
                value = float("nan")
            elif isinstance(self.current_fibers, str):
                value = self.vtk_viewer.tractography.get_scalar_from_structs(metric)
            else:
                value = self.vtk_viewer.tractography.get_scalar_from_db(
                    metric, self.current_fibers)
        except Exception as e:
            self._log.exception("Error al calcular escalar de fibras: %s", e)
            value = float("nan")
        if np.isnan(value):
            self.ui.fibers_scalar_value.clear()
        else:
            self.ui.fibers_scalar_value.setText(format(value, ",g"))

    def _on_export_fiber_scalars(self):
        if self._controller:
            self._controller.log_action("Export fiber scalars to DB")

    def _on_displayed_bundles_changed(self):
        selected = self.fibers_list_model.get_selected()
        self.vtk_viewer.tractography.set_active_db_tracts(selected)

    def _on_fibers_context_menu(self, pos):
        global_pos = self.ui.bundles_list.mapToGlobal(pos)
        selection = self.ui.bundles_list.currentIndex()
        fiber_name = self.fibers_list_model.data(selection, QtCore.Qt.DisplayRole)
        menu = QtWidgets.QMenu()
        remove_action = QtWidgets.QAction("Delete %s" % fiber_name, None)

        def remove_item(*args):
            ans = QtWidgets.QMessageBox.question(
                self, "Confirmar eliminación",
                "¿Eliminar bundle %s?\nEsta acción no se puede deshacer." % fiber_name,
                QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.Abort
            )
            if ans == QtWidgets.QMessageBox.Yes:
                fiber_id = self.fibers_list_model.data(selection, QtCore.Qt.UserRole)
                remove_bundle(fiber_id)
                self.fibers_list_model.refresh_model()

        remove_action.triggered.connect(remove_item)
        menu.addAction(remove_action)
        menu.exec_(global_pos)

    def _on_save_fibers_bundle(self):
        checkpoints = self.structures_tree_model.get_selected_structures()
        index = self.ui.fibers_from_segments_box.currentIndex()
        through_all = (index == 2)
        dialog = SaveFibersBundleDialog(checkpoints, through_all)
        dialog.exec_()
        self.fibers_list_model.refresh_model()

    def _on_tracula_changed(self):
        selected = self.tracula_model.get_selected()
        self.vtk_viewer.tracula.set_bundles(selected)

    def _on_surfaces_changed(self, event=None):
        self._collect_surfaces_state()
        self._apply_surfaces()
        if self._controller:
            self._controller.log_action("Changed cortical surfaces")

    def _collect_surfaces_state(self):
        self.surfaces_state["left"] = self.ui.surface_left_check.isChecked()
        self.surfaces_state["right"] = self.ui.surface_right_check.isChecked()
        self.surfaces_state["surf"] = str(self.ui.surface_select_combo.currentText())
        self.surfaces_state["scalar_idx"] = self.ui.surface_scalars_combo.currentIndex()
        self.surfaces_state["color_bar"] = self.ui.surface_color_bar_check.isChecked()
        self.surfaces_state["opacity"] = int(self.ui.surf_opacity_slider.value())

    def _apply_surfaces(self):
        scalars = surfaces_scalars_dict.get(self.surfaces_state.get("scalar_idx", 0), "curv")
        self.vtk_viewer.surface.set_hemispheres(
            self.surfaces_state.get("left", False),
            self.surfaces_state.get("right", False),
            skip_render=True
        )
        self.vtk_viewer.surface.set_surface(
            self.surfaces_state.get("surf", "pial"), skip_render=True)
        self.vtk_viewer.surface.set_scalars(scalars, skip_render=True)
        self.vtk_viewer.surface.set_opacity(
            self.surfaces_state.get("opacity", 100), skip_render=True)
        self.vtk_viewer.surface.show_color_bar(
            self.surfaces_state.get("color_bar", False), skip_render=True)
        self.vtk_viewer.ren_win.Render()

    def _on_demo_mode_toggled(self, active):
        if active:
            interval, ok = QtWidgets.QInputDialog.getInt(
                self, "Intervalo del loop", "Intervalo (s):", 20, 0, 1000)
            if ok:
                self.__demo_timer.start(interval * 1000)
            else:
                self.ui.actionAuto_loop.setChecked(False)
        else:
            self.__demo_timer.stop()

    def _on_take_screenshot(self):
        file_name, _ = QtWidgets.QFileDialog.getSaveFileName(
            self, "Guardar captura", "", "PNG Image (*.png)")
        if file_name:
            if not file_name.lower().endswith(".png"):
                file_name += ".png"
            save_ren_win_picture(self.vtk_viewer.ren_win, file_name, 4)

    def _save_screenshot(self, scenario_index):
        file_name = "scenario_%d.png" % scenario_index
        dyn_root = self._service.get_dynamic_data_root()
        file_path = os.path.join(dyn_root, "braviz_data", "scenarios", file_name)
        save_ren_win_picture(self.vtk_viewer.ren_win, file_path)

    def _on_launch_subject_variable_dialog(self):
        params = {}
        initial_selection = self.subjects_model.get_current_columns()
        dialog = GenericVariableSelectDialog(
            params, multiple=True, initial_selection_names=initial_selection)
        res = dialog.exec_()
        if res == QtWidgets.QDialog.Accepted:
            new_selection = params.get("checked")
            if new_selection is not None:
                self.subjects_model.set_var_columns(new_selection)

    def _on_launch_details_variable_dialog(self):
        params = {}
        initial_selection = self.subject_details_model.get_current_variables()
        current_subject = self._controller.get_current_subject() if self._controller else None
        current_sample = self.sample_manager.current_sample
        dialog = GenericVariableSelectDialog(
            params, multiple=True, initial_selection_idx=initial_selection,
            sample=current_sample, highlight=current_subject)
        dialog.exec_()
        new_selection = params.get("checked")
        if new_selection is not None:
            self.subject_details_model.set_variables(sorted(new_selection))

    # ─────────────────────────────────────────────────────────────────────────
    # Inicio
    # ─────────────────────────────────────────────────────────────────────────

    def start(self):
        """Inicializa el widget VTK y carga el sujeto inicial."""
        self.vtk_widget.initialize_widget()
        try:
            self.__image_combo_manager.set_image("IMAGE", "MRI")
        except Exception as e:
            self.show_error(str(e))
        self._refresh_image_controls_after_vtk_image_change(slice_from_vtk=True)

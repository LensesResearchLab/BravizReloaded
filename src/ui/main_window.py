import sys
import os
from PyQt6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QListWidget,
    QLineEdit,
    QLabel,
    QStackedWidget,
    QPushButton,
    QSplitter,
    QMessageBox,
    QProgressBar,
    QFrame,
    QTextBrowser,
    QTabWidget,
    QFileDialog,
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont

import numpy as np
import scipy.ndimage as ndi
import nibabel as nib

from src.core.data_loader import DataLoader, PatientMetadata
from src.ui.viewer_2d import Viewer2D
from src.ui.viewer_3d import Viewer3D
from src.ui.series_selection_widget import SeriesSelectionWidget

class ScanThread(QThread):
    finished = pyqtSignal(list)
    
    def __init__(self, loader, path):
        super().__init__()
        self.loader = loader
        self.path = path
        
    def run(self):
        # Now using deep_scan=True to pre-load all DICOM series info
        # This might be slow, but user requested it at startup
        patients = self.loader.scan_directory(self.path, deep_scan=True)
        self.finished.emit(patients)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Braviz Reloaded - Advanced Medical Imaging")
        self.resize(1280, 850)

        # Theme state (dark by default). Can be changed from Settings tab.
        self.current_theme = "dark"  # 'dark' or 'light'
        self._apply_theme()
        
        self.data_loader = DataLoader()
        self.current_patients = []
        self.processed_list_data = []
        self.raw_list_data = []
        
        # State tracking
        self.selected_patient = None
        self.current_mode = None # 'RAW' or 'PROCESSED'
        self.current_volume = None  # numpy array of last loaded volume
        self.current_affine = None  # affine of last loaded volume
        
        # Main layout container
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QVBoxLayout(self.central_widget)
        
        # Stacked Widget for navigation
        self.stack = QStackedWidget()
        self.main_layout.addWidget(self.stack)
        
        # Define Pages
        self.page_main = QWidget()
        self.init_main_ui()
        self.stack.addWidget(self.page_main)
        
        self.series_selector = SeriesSelectionWidget()
        self.series_selector.series_selected.connect(self.on_series_selected)
        self.series_selector.back_clicked.connect(self.go_to_main_menu)
        self.stack.addWidget(self.series_selector)
        
        self.page_viewer = QWidget()
        self.init_viewer_ui()
        self.stack.addWidget(self.page_viewer)
        
        # Status Bar
        self.status_bar = self.statusBar()
        
        # Start scanning automatically
        dicom_root = os.path.join(os.getcwd(), "Dicoms")
        self.start_scanning(dicom_root)

    # =====================
    # THEME HANDLING
    # =====================
    def _apply_theme(self):
        """Apply application-wide stylesheet based on current_theme."""
        if self.current_theme == "dark":
            # Dark theme (current default)
            self.setStyleSheet("""
                QMainWindow {
                    background-color: #1e1e1e;
                    color: #ffffff;
                }
                QWidget {
                    background-color: #1e1e1e;
                    color: #e0e0e0;
                    font-family: 'Segoe UI', 'Roboto', sans-serif;
                }
                QLabel {
                    color: #ffffff;
                }
                QLineEdit {
                    padding: 8px;
                    border: 1px solid #3e3e3e;
                    border-radius: 4px;
                    background-color: #2d2d2d;
                    color: #ffffff;
                    selection-background-color: #007acc;
                }
                QListWidget {
                    background-color: #252526;
                    border: 1px solid #3e3e3e;
                    border-radius: 4px;
                    outline: 0;
                }
                QListWidget::item {
                    padding: 8px;
                    border-bottom: 1px solid #2d2d2d;
                }
                QListWidget::item:selected {
                    background-color: #094771;
                    color: white;
                }
                QListWidget::item:hover {
                    background-color: #2a2d2e;
                }
                QFrame#panelFrame {
                    background-color: #252526;
                    border-radius: 8px;
                }
                QWidget#viewerToolbar {
                    background-color: #2d2d2d;
                    border-bottom: 1px solid #3e3e3e;
                }
                QPushButton {
                    padding: 8px 16px;
                    background-color: #0e639c;
                    color: white;
                    border: none;
                    border-radius: 4px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #1177bb;
                }
                QPushButton:pressed {
                    background-color: #094771;
                }
                QProgressBar {
                    border: none;
                    background-color: #2d2d2d;
                    height: 4px;
                    text-align: center;
                }
                QProgressBar::chunk {
                    background-color: #007acc;
                }
                QSplitter::handle {
                    background-color: #3e3e3e;
                }
                QTabWidget::pane {
                    border: 1px solid #3e3e3e;
                    background: #1e1e1e;
                }
                QTabBar::tab {
                    background: #2d2d2d;
                    padding: 8px 20px;
                    color: #aaaaaa;
                    border-top-left-radius: 4px;
                    border-top-right-radius: 4px;
                }
                QTabBar::tab:selected {
                    background: #1e1e1e;
                    color: #ffffff;
                    border-top: 2px solid #007acc;
                }
                QStatusBar {
                    background-color: #1e1e1e;
                    color: #aaaaaa;
                }
            """)
        else:
            # Light theme (white background)
            self.setStyleSheet("""
                QMainWindow {
                    background-color: #f5f5f5;
                    color: #000000;
                }
                QWidget {
                    background-color: #f5f5f5;
                    color: #202020;
                    font-family: 'Segoe UI', 'Roboto', sans-serif;
                }
                QLabel {
                    color: #202020;
                }
                QLineEdit {
                    padding: 8px;
                    border: 1px solid #c0c0c0;
                    border-radius: 4px;
                    background-color: #ffffff;
                    color: #202020;
                    selection-background-color: #007acc;
                }
                QListWidget {
                    background-color: #ffffff;
                    border: 1px solid #c0c0c0;
                    border-radius: 4px;
                    outline: 0;
                }
                QListWidget::item {
                    padding: 8px;
                    border-bottom: 1px solid #e0e0e0;
                }
                QListWidget::item:selected {
                    background-color: #007acc;
                    color: white;
                }
                QListWidget::item:hover {
                    background-color: #eaeaea;
                }
                QFrame#panelFrame {
                    background-color: #ffffff;
                    border-radius: 8px;
                }
                QWidget#viewerToolbar {
                    background-color: #e0e0e0;
                    border-bottom: 1px solid #d0d0d0;
                }
                QPushButton {
                    padding: 8px 16px;
                    background-color: #007acc;
                    color: white;
                    border: none;
                    border-radius: 4px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #1593e5;
                }
                QPushButton:pressed {
                    background-color: #005a9e;
                }
                QProgressBar {
                    border: none;
                    background-color: #e0e0e0;
                    height: 4px;
                    text-align: center;
                }
                QProgressBar::chunk {
                    background-color: #007acc;
                }
                QSplitter::handle {
                    background-color: #d0d0d0;
                }
                QTabWidget::pane {
                    border: 1px solid #d0d0d0;
                    background: #f5f5f5;
                }
                QTabBar::tab {
                    background: #e0e0e0;
                    padding: 8px 20px;
                    color: #404040;
                    border-top-left-radius: 4px;
                    border-top-right-radius: 4px;
                }
                QTabBar::tab:selected {
                    background: #ffffff;
                    color: #202020;
                    border-top: 2px solid #007acc;
                }
                QStatusBar {
                    background-color: #f5f5f5;
                    color: #404040;
                }
            """)

    def init_main_ui(self):
        layout = QVBoxLayout(self.page_main)
        
        # Header
        header_layout = QHBoxLayout()
        lbl_title = QLabel("Braviz Reloaded")
        lbl_title.setStyleSheet("font-size: 28px; font-weight: bold; color: #007acc;")
        header_layout.addWidget(lbl_title)
        header_layout.addStretch()
        layout.addLayout(header_layout)
        
        # Tabs (Selection vs Bibliography vs Settings)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        
        # Tab 1: Patient Selection
        self.tab_selection = QWidget()
        self.init_selection_tab()
        self.tabs.addTab(self.tab_selection, "Patient Data")
        
        # Tab 2: Bibliography / Help
        self.tab_biblio = QWidget()
        self.init_biblio_tab()
        self.tabs.addTab(self.tab_biblio, "Learn (Bibliography)")

        # Tab 3: Settings (Theme, etc.)
        self.tab_settings = QWidget()
        self.init_settings_tab()
        self.tabs.addTab(self.tab_settings, "Settings")
        
        # Progress Bar at bottom
        self.progress = QProgressBar()
        self.progress.setVisible(False)
        layout.addWidget(self.progress)

    def init_settings_tab(self):
        """Simple settings panel for theme selection."""
        layout = QVBoxLayout(self.tab_settings)
        layout.setContentsMargins(20, 20, 20, 20)

        lbl_title = QLabel("Appearance")
        lbl_title.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(lbl_title)

        layout.addWidget(QLabel("Choose the global color theme for the application."))

        row = QHBoxLayout()
        row.addWidget(QLabel("Theme:"))

        from PyQt6.QtWidgets import QComboBox  # local import to avoid clutter at top
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["Dark (Black)", "Light (White)"])
        # Sync current selection with internal state
        if self.current_theme == "dark":
            self.theme_combo.setCurrentIndex(0)
        else:
            self.theme_combo.setCurrentIndex(1)
        self.theme_combo.currentIndexChanged.connect(self.on_theme_changed)
        row.addWidget(self.theme_combo)
        row.addStretch()

        layout.addLayout(row)

        layout.addStretch()

    def on_theme_changed(self, index: int):
        """Callback from Settings tab: user toggled theme combo."""
        self.current_theme = "dark" if index == 0 else "light"
        self._apply_theme()

    def init_selection_tab(self):
        layout = QHBoxLayout(self.tab_selection)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # --- Left Column: Processed Data (NIfTI) ---
        left_frame = QFrame()
        left_frame.setObjectName("panelFrame")
        left_layout = QVBoxLayout(left_frame)
        
        lbl_processed = QLabel("Processed Data (NIfTI)")
        lbl_processed.setStyleSheet("font-size: 18px; font-weight: bold; color: #4ec9b0; border: none;")
        left_layout.addWidget(lbl_processed)
        
        left_layout.addWidget(QLabel("Standardized anatomical volumes."))
        
        self.search_processed = QLineEdit()
        self.search_processed.setPlaceholderText("Search Processed...")
        self.search_processed.textChanged.connect(self.filter_processed_list)
        left_layout.addWidget(self.search_processed)
        
        self.list_processed = QListWidget()
        self.list_processed.itemDoubleClicked.connect(self.on_processed_item_clicked)
        left_layout.addWidget(self.list_processed)
        
        btn_load_processed = QPushButton("Load Processed Volume")
        btn_load_processed.clicked.connect(self.on_processed_item_clicked)
        btn_load_processed.setStyleSheet("background-color: #4ec9b0; color: #1e1e1e;")
        left_layout.addWidget(btn_load_processed)
        
        layout.addWidget(left_frame)
        
        # --- Right Column: Raw Data (DICOM) ---
        right_frame = QFrame()
        right_frame.setObjectName("panelFrame")
        right_layout = QVBoxLayout(right_frame)
        
        lbl_raw = QLabel("Raw Data (DICOM)")
        lbl_raw.setStyleSheet("font-size: 18px; font-weight: bold; color: #ce9178; border: none;")
        right_layout.addWidget(lbl_raw)
        
        right_layout.addWidget(QLabel("Original scanner output (T1, T2, fMRI, DTI)."))
        
        self.search_raw = QLineEdit()
        self.search_raw.setPlaceholderText("Search Raw...")
        self.search_raw.textChanged.connect(self.filter_raw_list)
        right_layout.addWidget(self.search_raw)
        
        self.list_raw = QListWidget()
        self.list_raw.itemDoubleClicked.connect(self.on_raw_item_clicked)
        right_layout.addWidget(self.list_raw)
        
        btn_load_raw = QPushButton("Select Modality & Load")
        btn_load_raw.clicked.connect(self.on_raw_item_clicked)
        btn_load_raw.setStyleSheet("background-color: #ce9178; color: #1e1e1e;")
        right_layout.addWidget(btn_load_raw)
        
        layout.addWidget(right_frame)

    def init_biblio_tab(self):
        layout = QVBoxLayout(self.tab_biblio)
        
        browser = QTextBrowser()
        browser.setOpenExternalLinks(True)
        browser.setStyleSheet("border: none; font-size: 14px; padding: 20px;")
        
        # Educational Content
        html_content = """
        <h1 style="color: #007acc;">Understanding Medical Imaging</h1>
        
        <h3>What is DICOM?</h3>
        <p><b>DICOM (Digital Imaging and Communications in Medicine)</b> is the international standard for medical images. 
        Unlike a simple JPEG, a DICOM file contains both the image data and patient metadata (ID, scan parameters, etc.).</p>
        
        <hr>
        
        <h2 style="color: #ce9178;">Modalities Explained</h2>
        
        <h3>1. Structural MRI (T1 / T2 / FLAIR)</h3>
        <p>These sequences provide high-resolution anatomical details.</p>
        <ul>
            <li><b>T1-Weighted:</b> Good for viewing gray vs. white matter. Fluid appears dark.</li>
            <li><b>T2-Weighted:</b> Fluid (CSF) appears bright. Good for detecting edema.</li>
            <li><b>FLAIR:</b> Similar to T2 but suppresses normal fluid signals, making lesions (like Multiple Sclerosis) stand out clearly. Note: These often have "thick slices" (anisotropy).</li>
        </ul>
        
        <h3>2. Functional MRI (fMRI)</h3>
        <p>Measures brain activity by detecting changes associated with blood flow (BOLD signal). 
        When an area of the brain is in use, blood flow to that region also increases.</p>
        <p><i>Note: These images have lower resolution (64x64) but capture time dynamics (4D).</i></p>
        
        <h3>3. Diffusion Tensor Imaging (DTI)</h3>
        <p>Maps the diffusion process of molecules, mainly water, in biological tissues. 
        It is used to visualize white matter tracts (neural pathways) in the brain.</p>
        
        <hr>
        
        <h3>Why do some images look pixelated in 3D?</h3>
        <p><b>Anisotropy:</b> Some clinical scans (like FLAIR) take slices every 5mm to save time. 
        When viewed in 3D, the software has to stretch pixels to fill the gaps, causing a "stepped" look.</p>
        <p><b>Native Resolution:</b> fMRI and DTI prioritize speed over detail, resulting in "blocky" 3D volumes.</p>
        """
        
        browser.setHtml(html_content)
        layout.addWidget(browser)

    def init_viewer_ui(self):
        layout = QVBoxLayout(self.page_viewer)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Toolbar
        toolbar_widget = QWidget()
        toolbar_widget.setObjectName("viewerToolbar")
        # Altura fija pequeña para no robar espacio vertical
        toolbar_widget.setFixedHeight(40)
        toolbar = QHBoxLayout(toolbar_widget)
        toolbar.setContentsMargins(8, 4, 8, 4)
        toolbar.setSpacing(10)
        
        btn_back = QPushButton("← Back")
        btn_back.setFixedWidth(80)
        btn_back.clicked.connect(self.go_back)
        toolbar.addWidget(btn_back)
        
        # Title Label for Viewer
        self.lbl_viewer_title = QLabel("Viewer")
        # Fuente un poco más pequeña y sin márgenes extra
        self.lbl_viewer_title.setStyleSheet("font-size: 13px; font-weight: bold; color: #ffffff;")
        toolbar.addWidget(self.lbl_viewer_title)

        # Improve Quality button (isotropic resampling, principalmente para DICOM Raw)
        self.btn_improve = QPushButton("Improve Quality")
        self.btn_improve.setToolTip("Resample current volume to isotropic voxels (better 3D, especially for FLAIR/DTI).")
        self.btn_improve.clicked.connect(self.improve_quality)
        toolbar.addWidget(self.btn_improve)

        # Export NIfTI button
        self.btn_export = QPushButton("Export NIfTI")
        self.btn_export.setToolTip("Export current volume as a NIfTI file (.nii.gz).")
        self.btn_export.clicked.connect(self.export_nifti)
        toolbar.addWidget(self.btn_export)
        
        toolbar.addStretch()
        layout.addWidget(toolbar_widget)
        
        # Viewer Container (Splitter)
        self.viewer_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.viewer_splitter.setHandleWidth(2)
        layout.addWidget(self.viewer_splitter)
        
        # Placeholders for viewers
        self.container_2d = QWidget()
        self.container_3d = QWidget()
        
    def start_scanning(self, path):
        self.status_bar.showMessage(f"Scanning directory deeply (this may take a while)...: {path}")
        self.progress.setVisible(True)
        self.progress.setRange(0, 0) # Infinite spinner
        
        self.scan_thread = ScanThread(self.data_loader, path)
        self.scan_thread.finished.connect(self.on_scan_finished)
        self.scan_thread.start()

    def on_scan_finished(self, patients):
        self.progress.setVisible(False)
        self.current_patients = patients
        self.status_bar.showMessage(f"Ready. Found {len(patients)} datasets.")
        self.update_lists(patients)
        
    def update_lists(self, patients):
        self.processed_list_data = [p for p in patients if p.data_type == "NIFTI"]
        self.raw_list_data = [p for p in patients if p.data_type == "DICOM"]
        
        self.list_processed.clear()
        for p in self.processed_list_data:
            self.list_processed.addItem(f"{p.patient_id} - {p.description}")
            
        self.list_raw.clear()
        for p in self.raw_list_data:
            self.list_raw.addItem(f"{p.patient_id} - {p.description}")
            
    def filter_processed_list(self, text):
        text = text.lower()
        self.list_processed.clear()
        for p in self.processed_list_data:
            if text in p.patient_id.lower():
                self.list_processed.addItem(f"{p.patient_id} - {p.description}")

    def filter_raw_list(self, text):
        text = text.lower()
        self.list_raw.clear()
        for p in self.raw_list_data:
            if text in p.patient_id.lower():
                self.list_raw.addItem(f"{p.patient_id} - {p.description}")
        
    def get_patient_from_item(self, item_text, data_list):
        for p in data_list:
            if f"{p.patient_id} - {p.description}" == item_text:
                return p
        return None

    def on_processed_item_clicked(self):
        item = self.list_processed.currentItem()
        if not item: return
        
        patient = self.get_patient_from_item(item.text(), self.processed_list_data)
        if patient:
            self.current_mode = 'PROCESSED'
            self.selected_patient = patient
            self.load_volume_safe(patient, description="Processed Volume")

    def on_raw_item_clicked(self):
        item = self.list_raw.currentItem()
        if not item: return
        
        patient = self.get_patient_from_item(item.text(), self.raw_list_data)
        if patient:
            self.current_mode = 'RAW'
            self.selected_patient = patient
            self.open_modality_selection(patient)

    def open_modality_selection(self, patient):
        if not patient.series_info:
             QMessageBox.warning(self, "Info", "No series info found (or empty).")
             return
        self.show_series_page(patient, patient.series_info)

    def show_series_page(self, patient, series_list):
        self.status_bar.showMessage("Select a modality.")
        self.series_selector.set_data(patient.patient_id, series_list)
        self.stack.setCurrentIndex(1) # Page 1: Series Selection

    def on_series_selected(self, uid, description):
        if self.selected_patient:
            self.load_volume_safe(self.selected_patient, series_uid=uid, description=description)

    def load_volume_safe(self, patient, series_uid=None, description=""):
        self.status_bar.showMessage(f"Loading {patient.patient_id}...")
        self.progress.setVisible(True)
        
        try:
            volume, affine = self.data_loader.load_volume(patient, series_uid)

            # Save current volume/affine so we can apply operations (e.g. resampling)
            self.current_volume = volume
            self.current_affine = affine

            self.setup_viewers(volume, affine)
            self.lbl_viewer_title.setText(f"Visualizing: {patient.patient_id} | {description}")
            self.stack.setCurrentIndex(2) # Go to viewer page (Page 2)
            self.status_bar.showMessage(f"Loaded {patient.patient_id}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load volume: {str(e)}")
            self.status_bar.showMessage("Error loading volume.")
        finally:
            self.progress.setVisible(False)

    def setup_viewers(self, volume, affine):
        # 1. Clean up old splitter
        while self.viewer_splitter.count():
            child = self.viewer_splitter.widget(0)
            child.setParent(None)
            child.deleteLater()
            
        # 2. Create new Viewers
        self.view_2d = Viewer2D(volume, affine)
        self.view_3d = Viewer3D(volume, affine)
        
        self.viewer_splitter.addWidget(self.view_2d)
        self.viewer_splitter.addWidget(self.view_3d)
        self.viewer_splitter.setSizes([600, 600]) # 50/50 split

    # =====================
    # Volume Utilities
    # =====================
    def improve_quality(self):
        """
        Re-muestrea el volumen actual a vóxeles isótropos.
        Pensado principalmente para DICOM Raw con cortes gruesos (FLAIR, DTI, fMRI).
        """
        if self.current_volume is None or self.current_affine is None:
            QMessageBox.information(self, "Improve Quality", "No volume is currently loaded.")
            return

        # Solo mostramos un aviso suave si no es RAW, pero permitimos usarlo igualmente
        if self.current_mode != "RAW":
            ret = QMessageBox.question(
                self,
                "Improve Quality",
                "This dataset is not marked as RAW DICOM. Do you still want to resample it?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if ret != QMessageBox.StandardButton.Yes:
                return

        vol = self.current_volume
        aff = self.current_affine

        # Espaciado aproximado por eje desde la diagonal del affine
        spacing = np.array([
            abs(aff[0, 0]),
            abs(aff[1, 1]),
            abs(aff[2, 2]),
        ], dtype=float)

        # Si ya es casi isótropo, no hacemos nada
        if np.allclose(spacing, spacing[0], rtol=0.01, atol=0.01):
            QMessageBox.information(self, "Improve Quality", "Current volume already has (almost) isotropic voxels.")
            return

        # Target spacing: el más pequeño (mejor resolución)
        target = float(spacing.min())
        zoom_factors = spacing / target  # factor por eje

        self.status_bar.showMessage("Resampling volume to isotropic voxels... This may take a moment.")
        self.progress.setVisible(True)
        self.progress.setRange(0, 0)
        try:
            # Orden=1: interpolación lineal (balance calidad / velocidad)
            vol_iso = ndi.zoom(vol, zoom_factors, order=1)

            # Actualizar affine: misma orientación, distinto espaciado
            new_aff = aff.copy()
            for i in range(3):
                sign = 1.0 if aff[i, i] >= 0 else -1.0
                new_aff[i, i] = sign * target

            # Guardar y refrescar visores
            self.current_volume = vol_iso
            self.current_affine = new_aff
            self.setup_viewers(vol_iso, new_aff)
            self.status_bar.showMessage("Volume resampled to isotropic voxels.")
        except Exception as e:
            QMessageBox.critical(self, "Improve Quality", f"Failed to resample volume: {e}")
            self.status_bar.showMessage("Error while resampling.")
        finally:
            self.progress.setVisible(False)

    def export_nifti(self):
        """
        Exporta el volumen actual (ya sea RAW o procesado, re-muestreado o no)
        a un archivo NIfTI (.nii o .nii.gz) usando nibabel.
        """
        if self.current_volume is None or self.current_affine is None or self.selected_patient is None:
            QMessageBox.information(self, "Export NIfTI", "No volume is currently loaded.")
            return

        # Sugerir un nombre de archivo amigable
        default_name = f"{self.selected_patient.patient_id}_export.nii.gz"
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export NIfTI",
            default_name,
            "NIfTI files (*.nii *.nii.gz)"
        )

        if not file_path:
            return  # user cancelled

        try:
            img = nib.Nifti1Image(self.current_volume.astype(np.float32), self.current_affine)
            nib.save(img, file_path)
            QMessageBox.information(self, "Export NIfTI", f"Volume successfully exported to:\n{file_path}")
        except Exception as e:
            QMessageBox.critical(self, "Export NIfTI", f"Failed to export NIfTI:\n{e}")

    def go_back(self):
        if self.current_mode == 'RAW':
            self.stack.setCurrentIndex(1) 
        else:
            self.stack.setCurrentIndex(0)

    def go_to_main_menu(self):
        self.stack.setCurrentIndex(0)

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QSlider, QLabel, QComboBox, QPushButton
from PyQt6.QtCore import Qt
import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure

class Viewer2D(QWidget):
    def __init__(self, volume: np.ndarray, affine: np.ndarray):
        super().__init__()
        self.volume = volume
        self.affine = affine
        
        # Default axis: Z (Axial)
        self.current_axis = 2 
        self.current_slice = volume.shape[2] // 2
        
        # Measurement tool state
        self.measure_mode = False
        self.measure_points = []  # list of (x, y) in image coords
        self.measure_line = None
        self.measure_text = None
        
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        
        # Matplotlib Figure
        self.figure = Figure(figsize=(5, 4), dpi=100, facecolor='#1e1e1e') # Dark background
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.ax = self.figure.add_subplot(111)
        self.ax.set_facecolor('black')
        # Maximizar área útil dentro del widget
        self.figure.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
        layout.addWidget(self.canvas)
        
        # Connect click handler for measurement tool
        self.canvas.mpl_connect('button_press_event', self.on_canvas_click)
        
        # Controls
        controls_layout = QHBoxLayout()
        controls_layout.setContentsMargins(5, 5, 5, 5)
        
        # Axis selector
        self.axis_combo = QComboBox()
        self.axis_combo.addItems(["Sagittal (X)", "Coronal (Y)", "Axial (Z)"])
        self.axis_combo.setCurrentIndex(2) # Default Z
        self.axis_combo.currentIndexChanged.connect(self.change_axis)
        controls_layout.addWidget(QLabel("Axis:"))
        controls_layout.addWidget(self.axis_combo)
        
        # Colormap selector
        self.cmap_combo = QComboBox()
        self.cmap_combo.addItems(["gray", "bone", "jet", "hot", "cool", "viridis", "magma", "inferno"])
        self.cmap_combo.currentTextChanged.connect(self.change_cmap)
        controls_layout.addWidget(QLabel("Color:"))
        controls_layout.addWidget(self.cmap_combo)
        
        # Measurement button
        self.btn_measure = QPushButton("Measure (2 clicks)")
        self.btn_measure.clicked.connect(self.start_measurement)
        controls_layout.addWidget(self.btn_measure)
        
        # Slider
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setMinimum(0)
        self.slider.setMaximum(self.volume.shape[2] - 1)
        self.slider.setValue(self.current_slice)
        self.slider.valueChanged.connect(self.update_slice)
        controls_layout.addWidget(QLabel("Slice:"))
        controls_layout.addWidget(self.slider)
        
        self.slice_label = QLabel(f"{self.current_slice}")
        self.slice_label.setFixedWidth(40)
        self.slice_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        controls_layout.addWidget(self.slice_label)
        
        layout.addLayout(controls_layout)
        
        # Initial Plot
        self.plot_slice()

    # =====================
    # Measurement Tool Logic
    # =====================
    def start_measurement(self):
        """Activate measurement mode: next two clicks define a segment."""
        self.measure_mode = True
        self.measure_points = []
        # Clear any previous measurement overlay
        self._clear_measurement_artists()

    def on_canvas_click(self, event):
        if not self.measure_mode:
            return
        if event.inaxes != self.ax:
            return
        if event.xdata is None or event.ydata is None:
            return
        
        # Register point
        self.measure_points.append((event.xdata, event.ydata))
        
        if len(self.measure_points) == 2:
            # We have two points -> compute distance and draw
            self._draw_measurement()
            # Exit measurement mode (require button to start again)
            self.measure_mode = False

    def _clear_measurement_artists(self):
        if self.measure_line is not None:
            try:
                self.measure_line.remove()
            except Exception:
                pass
            self.measure_line = None
        if self.measure_text is not None:
            try:
                self.measure_text.remove()
            except Exception:
                pass
            self.measure_text = None
        self.canvas.draw_idle()

    def _draw_measurement(self):
        if len(self.measure_points) != 2:
            return
        (x1, y1), (x2, y2) = self.measure_points
        
        # Clear previous
        self._clear_measurement_artists()
        
        # Compute distance in mm using affine spacing (approximate in-plane)
        # Assuming affine diagonal encodes voxel spacing along X, Y, Z
        spacing_x = abs(self.affine[0, 0]) if self.affine is not None is not False else 1.0
        spacing_y = abs(self.affine[1, 1]) if self.affine is not None is not False else 1.0
        
        dx_vox = (x2 - x1)
        dy_vox = (y2 - y1)
        dist_mm = np.sqrt((dx_vox * spacing_x) ** 2 + (dy_vox * spacing_y) ** 2)
        
        # Draw line
        (self.measure_line,) = self.ax.plot([x1, x2], [y1, y2], color='yellow', linewidth=1.5)
        
        # Place text near the middle
        xm = (x1 + x2) / 2.0
        ym = (y1 + y2) / 2.0
        self.measure_text = self.ax.text(
            xm,
            ym,
            f"{dist_mm:.1f} mm",
            color='yellow',
            fontsize=9,
            ha='center',
            va='bottom',
            bbox=dict(boxstyle='round,pad=0.2', facecolor='black', edgecolor='yellow', alpha=0.7),
        )
        
        self.canvas.draw_idle()

    # =====================
    # Slice / Axis / Cmap Logic
    # =====================
    def change_cmap(self, text):
        self.plot_slice()
        
    def change_axis(self, index):
        self.current_axis = index
        # Update slider limits based on new axis dimension
        max_dim = self.volume.shape[self.current_axis] - 1
        self.slider.setMaximum(max_dim)
        
        # Reset slice to middle
        self.current_slice = max_dim // 2
        self.slider.setValue(self.current_slice)
        self.plot_slice()
        
    def update_slice(self, value):
        self.current_slice = value
        self.slice_label.setText(f"{value}")
        self.plot_slice()

    def go_to_voxel(self, i: int, j: int, k: int):
        """
        Sincronización de crosshair desde 3D:
        centra el visor 2D en el corte axial correspondiente al índice k.
        (En el futuro se podría extender para mostrar también X/Y).
        """
        # Usamos siempre vista Axial (Z) para la sincronización inicial.
        self.current_axis = 2
        # Actualizar combo sin disparar múltiples eventos
        self.axis_combo.blockSignals(True)
        self.axis_combo.setCurrentIndex(2)
        self.axis_combo.blockSignals(False)

        max_dim = self.volume.shape[2] - 1
        k = int(np.clip(k, 0, max_dim))
        self.current_slice = k

        # Actualizar slider y etiqueta sin bucles infinitos
        self.slider.blockSignals(True)
        self.slider.setMaximum(max_dim)
        self.slider.setValue(k)
        self.slider.blockSignals(False)

        self.slice_label.setText(str(k))
        self.plot_slice()

    def plot_slice(self):
        # Clear axes and any measurement overlays (they don't survive slice changes)
        self.ax.clear()
        self._clear_measurement_artists()
        self.measure_points = []
        
        # Extract slice based on axis
        if self.current_axis == 0: # X - Sagittal
            slice_data = self.volume[self.current_slice, :, :]
            slice_data = np.rot90(slice_data)
            axis_label = "Sagittal"
        elif self.current_axis == 1: # Y - Coronal
            slice_data = self.volume[:, self.current_slice, :]
            slice_data = np.rot90(slice_data)
            axis_label = "Coronal"
        else: # Z - Axial
            slice_data = self.volume[:, :, self.current_slice]
            slice_data = np.rot90(slice_data)
            axis_label = "Axial"
            
        # Contrast Enhancement (Percentile)
        vmin, vmax = np.percentile(slice_data, [1, 99])
        
        current_cmap = self.cmap_combo.currentText()
        self.ax.imshow(slice_data, cmap=current_cmap, aspect='auto', vmin=vmin, vmax=vmax)
        
        title = self.ax.set_title(f"{axis_label} View - Slice {self.current_slice}")
        title.set_color('white') # Dark theme title
        self.ax.axis('off')
        
        self.canvas.draw()

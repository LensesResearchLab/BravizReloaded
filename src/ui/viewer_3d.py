from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QCheckBox, QComboBox, QSlider, QLabel, QPushButton
from PyQt6.QtCore import Qt, pyqtSignal
from pyvistaqt import QtInteractor
import pyvista as pv
import numpy as np

class Viewer3D(QWidget):
    # Emite índices de vóxel (i, j, k) cuando el usuario selecciona un punto en 3D
    crosshair_changed = pyqtSignal(int, int, int)
    def __init__(self, volume: np.ndarray, affine: np.ndarray):
        super().__init__()
        self.volume = volume
        self.affine = affine
        
        # Default State
        self.slice_indices = [
            self.volume.shape[0] // 2,
            self.volume.shape[1] // 2,
            self.volume.shape[2] // 2
        ]
        self.active_axis = 2 # Default Z (Axial)
        self.actors = [None, None, None] # X, Y, Z actors
        self.checkboxes = []
        
        # Volume rendering state
        self.volume_actor = None
        self.volume_opacity = 0.20  # 20% by default

        # Crosshair picking state
        self.pick_mode = False
        self.pick_actor = None
        self.marker_size = 5  # tamaño relativo (en “número de voxeles”)
        self.last_pick_world = None  # última posición seleccionada en coords de mundo
        
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        
        # 1. Plotter
        self.plotter = QtInteractor(self)
        layout.addWidget(self.plotter.interactor)
        
        # 2. Controls
        controls_widget = QWidget()
        controls_layout = QVBoxLayout(controls_widget)
        controls_layout.setContentsMargins(5, 5, 5, 5)
        
        # Row 1: Options (Checkboxes + Axis Selector + Colormap + Volume toggle)
        row1_layout = QHBoxLayout()
        
        # Checkboxes Group
        row1_layout.addWidget(QLabel("Visible Planes:"))
        axes_names = ["Sagittal (X)", "Coronal (Y)", "Axial (Z)"]
        
        for i in range(3):
            chk = QCheckBox(axes_names[i])
            chk.setChecked(True) # Default all visible
            chk.stateChanged.connect(lambda state, axis=i: self.toggle_plane(axis, state))
            row1_layout.addWidget(chk)
            self.checkboxes.append(chk)
            
        # Volume toggle
        self.chk_volume = QCheckBox("Volume 3D")
        self.chk_volume.stateChanged.connect(self.toggle_volume)
        row1_layout.addWidget(self.chk_volume)

        # Crosshair picking toggle
        self.btn_pick = QPushButton("Pick Crosshair")
        self.btn_pick.setToolTip("Click to enable picking. Then click a point in 3D to sync the axial slice in 2D.")
        self.btn_pick.clicked.connect(self.toggle_pick_mode)
        row1_layout.addWidget(self.btn_pick)
        
        row1_layout.addStretch()
        
        # Active Axis Selector
        row1_layout.addWidget(QLabel("Control Axis:"))
        self.combo_axis = QComboBox()
        self.combo_axis.addItems(axes_names)
        self.combo_axis.setCurrentIndex(self.active_axis)
        self.combo_axis.currentIndexChanged.connect(self.change_axis)
        row1_layout.addWidget(self.combo_axis)
        
        # Colormap Selector
        row1_layout.addWidget(QLabel("Color:"))
        self.cmap_combo = QComboBox()
        self.cmap_combo.addItems(["gray", "bone", "jet", "hot", "cool", "viridis", "magma", "inferno"])
        self.cmap_combo.currentTextChanged.connect(self.change_cmap)
        row1_layout.addWidget(self.cmap_combo)
        
        controls_layout.addLayout(row1_layout)
        
        # Row 2: Slice Slider
        row2_layout = QHBoxLayout()
        row2_layout.addWidget(QLabel("Slice:"))
        
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.valueChanged.connect(self.update_slice_position)
        row2_layout.addWidget(self.slider)
        
        self.lbl_slice = QLabel()
        self.lbl_slice.setFixedWidth(40)
        self.lbl_slice.setAlignment(Qt.AlignmentFlag.AlignCenter)
        row2_layout.addWidget(self.lbl_slice)
        
        controls_layout.addLayout(row2_layout)
        
        # Row 3: Volume Opacity Slider
        row3_layout = QHBoxLayout()
        row3_layout.addWidget(QLabel("Volume Opacity:"))
        
        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(5, 100)  # 5% .. 100%
        self.opacity_slider.setValue(int(self.volume_opacity * 100))
        self.opacity_slider.valueChanged.connect(self.change_volume_opacity)
        row3_layout.addWidget(self.opacity_slider)
        
        self.lbl_opacity = QLabel(f"{int(self.volume_opacity * 100)}%")
        self.lbl_opacity.setFixedWidth(40)
        self.lbl_opacity.setAlignment(Qt.AlignmentFlag.AlignCenter)
        row3_layout.addWidget(self.lbl_opacity)
        
        controls_layout.addLayout(row3_layout)

        # Row 4: Marker Size Slider
        row4_layout = QHBoxLayout()
        row4_layout.addWidget(QLabel("Marker Size:"))

        self.marker_slider = QSlider(Qt.Orientation.Horizontal)
        self.marker_slider.setRange(1, 30)  # número de vóxeles aprox.
        self.marker_slider.setValue(self.marker_size)
        self.marker_slider.valueChanged.connect(self.change_marker_size)
        row4_layout.addWidget(self.marker_slider)

        self.lbl_marker = QLabel(f"{self.marker_size}")
        self.lbl_marker.setFixedWidth(30)
        self.lbl_marker.setAlignment(Qt.AlignmentFlag.AlignCenter)
        row4_layout.addWidget(self.lbl_marker)

        controls_layout.addLayout(row4_layout)
        
        layout.addWidget(controls_widget)
        
        # 3. Data Initialization
        self.init_vtk_grid()
        
        # 4. Initial Render
        self.update_slider_limits()
        self.init_planes()
        
        self.plotter.add_bounding_box()
        self.plotter.show_axes()
        self.plotter.reset_camera()

    # =======================
    # Crosshair Picking Helpers
    # =======================
    def toggle_pick_mode(self):
        """
        Activa/desactiva el modo de selección de punto en 3D.
        Cuando está activo, el siguiente click en el volumen/planos actualizará el corte axial en 2D.
        """
        if not self.pick_mode:
            self.pick_mode = True
            self.btn_pick.setText("Picking...")
            # Habilitar picking con click izquierdo
            self.plotter.enable_point_picking(
                callback=self._on_point_picked,
                show_message=False,
                use_picker=True,
                left_clicking=True,
            )
        else:
            self.pick_mode = False
            self.btn_pick.setText("Pick Crosshair")
            try:
                self.plotter.disable_picking()
            except Exception:
                pass
            self._clear_pick_actor()

    def _clear_pick_actor(self):
        if self.pick_actor is not None:
            try:
                self.plotter.remove_actor(self.pick_actor)
            except Exception:
                pass
            self.pick_actor = None
    
    def _draw_pick_sphere(self, world):
        """Dibuja el marcador rojo en la posición de mundo dada."""
        self._clear_pick_actor()
        self.last_pick_world = np.array(world, dtype=float)
        try:
            base = min(self.grid.spacing)
        except Exception:
            base = 1.0
        # Escala relativa controlada por slider: marker_size ≈ número de vóxeles de radio
        radius = base * float(self.marker_size)
        sphere = pv.Sphere(radius=radius, center=self.last_pick_world, theta_resolution=24, phi_resolution=24)
        # color rojo puro para diferenciarlo bien
        self.pick_actor = self.plotter.add_mesh(sphere, color=(1.0, 0.0, 0.0))
        self.plotter.render()

    def _on_point_picked(self, picked):
        """
        Callback de PyVista cuando el usuario hace click en el volumen/planos.
        Convierte la posición en el mundo a índices de vóxel (i, j, k) y emite la señal.
        """
        if not self.pick_mode or picked is None:
            return

        # Dependiendo de la versión, 'picked' puede ser un array o un picker VTK
        if isinstance(picked, np.ndarray):
            world = picked
        elif hasattr(picked, "GetPickPosition"):
            world = np.array(picked.GetPickPosition())
        else:
            return

        if world is None or len(world) != 3:
            return

        # Convertir de coordenadas de mundo a índices de vóxel usando la inversa del affine
        try:
            inv_aff = np.linalg.inv(self.affine)
        except np.linalg.LinAlgError:
            return

        ijk_h = inv_aff @ np.array([world[0], world[1], world[2], 1.0], dtype=float)
        i, j, k = np.round(ijk_h[:3]).astype(int)

        # Clamp a los límites del volumen
        shape = self.volume.shape
        i = int(np.clip(i, 0, shape[0] - 1))
        j = int(np.clip(j, 0, shape[1] - 1))
        k = int(np.clip(k, 0, shape[2] - 1))

        # Dibujar una esfera/círculo rojo en el punto seleccionado
        self._draw_pick_sphere(world)

        self.crosshair_changed.emit(i, j, k)

        # Después de un pick, desactivar el modo para evitar clics accidentales
        self.pick_mode = False
        self.btn_pick.setText("Pick Crosshair")
        try:
            self.plotter.disable_picking()
        except Exception:
            pass

    # =======================
    # Volume Rendering Helpers
    # =======================
    def toggle_volume(self, state):
        enabled = (state != 0)
        if enabled:
            self.create_volume_actor()
        else:
            if self.volume_actor is not None:
                try:
                    self.plotter.remove_actor(self.volume_actor)
                except Exception:
                    pass
                self.volume_actor = None
                self.plotter.render()

    def create_volume_actor(self):
        # Remove previous volume if any
        if self.volume_actor is not None:
            try:
                self.plotter.remove_actor(self.volume_actor)
            except Exception:
                pass
            self.volume_actor = None
        
        arr = self.volume
        if arr.size == 0:
            return
        
        # Robust intensity window
        clim = [float(np.percentile(arr, 1)), float(np.percentile(arr, 99))]
        cmap = self.cmap_combo.currentText()
        
        # Opacity transfer function:
        #  - Valores muy bajos (aire / fondo negro) -> 0 transparencia
        #  - Valores medios / altos (tejido)       -> opacidad creciente
        # PyVista interpolará estos puntos a lo largo de clim.
        base_opacity = np.array([0.0, 0.0, 0.2, 0.7, 1.0], dtype=float)
        opacity = (self.volume_opacity * base_opacity).tolist()
        
        self.volume_actor = self.plotter.add_volume(
            self.grid,
            scalars="values",
            cmap=cmap,
            clim=clim,
            opacity=opacity,
            shade=False,
            show_scalar_bar=False,
        )
        self.plotter.render()

    def change_volume_opacity(self, value):
        self.volume_opacity = max(0.01, value / 100.0)
        self.lbl_opacity.setText(f"{value}%")
        # Más simple y robusto: recrear el volume actor con la nueva opacidad
        if self.chk_volume.isChecked():
            self.create_volume_actor()

    def change_marker_size(self, value):
        """Actualiza el tamaño del marcador y lo redibuja si hay un punto activo."""
        self.marker_size = max(1, int(value))
        self.lbl_marker.setText(str(self.marker_size))
        # Si ya hay un punto seleccionado, re-dibujarlo con el nuevo tamaño
        if self.last_pick_world is not None:
            self._draw_pick_sphere(self.last_pick_world)

    # =======================
    # Colormap / Grid / Planes
    # =======================
    def change_cmap(self, text):
        # Update slice planes
        for i in range(3):
            self.update_plane(i)
        # Update volume if enabled
        if self.chk_volume.isChecked():
            self.create_volume_actor()
        
    def init_vtk_grid(self):
        # Create PyVista Grid
        # Dimensions = shape + 1 for cell data to match voxels
        self.grid = pv.ImageData()
        self.grid.dimensions = np.array(self.volume.shape) + 1
        
        # Set spacing from affine
        spacing = (self.affine[0,0], self.affine[1,1], self.affine[2,2])
        self.grid.spacing = spacing
        
        # Add data
        self.grid.cell_data["values"] = self.volume.flatten(order="F")
        
    def init_planes(self):
        for i in range(3):
            self.update_plane(i)
            
    def update_slider_limits(self):
        max_dim = self.volume.shape[self.active_axis] - 1
        self.slider.setRange(0, max_dim)
        
        current_val = self.slice_indices[self.active_axis]
        self.slider.setValue(current_val)
        self.lbl_slice.setText(f"{current_val}")
        
    def change_axis(self, index):
        self.active_axis = index
        # Block signals to prevent double update during setup
        self.slider.blockSignals(True)
        self.update_slider_limits()
        self.slider.blockSignals(False)
        
    def update_slice_position(self, value):
        self.slice_indices[self.active_axis] = value
        self.lbl_slice.setText(f"{value}")
        self.update_plane(self.active_axis)
        
    def update_plane(self, axis):
        # remove old actor if exists
        if self.actors[axis] is not None:
            self.plotter.remove_actor(self.actors[axis])
            self.actors[axis] = None
            
        # Calculate physical position
        idx = self.slice_indices[axis]
        
        # Ensure index is within bounds (PyVista strictness)
        max_idx = self.volume.shape[axis] - 1
        if idx > max_idx: idx = max_idx
        if idx < 0: idx = 0
        
        spacing = self.grid.spacing
        origin = [0.0, 0.0, 0.0]
        # Center of the voxel at index `idx`. 
        # For cell data, we slice at the center of the voxel to get values.
        origin[axis] = (idx + 0.5) * spacing[axis]
        
        normal = [0, 0, 0]
        normal[axis] = 1
        
        # Create Slice
        try:
            # slice() produces a PolyData with the values
            slice_mesh = self.grid.slice(normal=normal, origin=origin)
            
            # Fix for Anisotropy rendering issues (e.g. FLAIR/DTI with huge gaps)
            if slice_mesh.n_points < 1:
                return

            # Calculate robust window/level (contrast)
            arr = self.volume
            if arr.size > 0:
                clim = [np.percentile(arr, 1), np.percentile(arr, 99)]
            else:
                clim = None

            # Add to scene
            current_cmap = self.cmap_combo.currentText()
            actor = self.plotter.add_mesh(
                slice_mesh,
                cmap=current_cmap,
                show_scalar_bar=False,
                reset_camera=False,
                interpolate_before_map=True,
                clim=clim,
            )
            
            # Set visibility based on checkbox
            is_visible = self.checkboxes[axis].isChecked()
            actor.SetVisibility(is_visible)
            
            self.actors[axis] = actor
            
        except Exception as e:
            print(f"Error slicing axis {axis}: {e}")

    def toggle_plane(self, axis, state):
        # State 0 = Unchecked, 2 = Checked
        is_checked = (state != 0)
        
        if self.actors[axis]:
            self.actors[axis].SetVisibility(is_checked)
        else:
            # If actor doesn't exist (maybe error before), try creating it
            if is_checked:
                self.update_plane(axis)

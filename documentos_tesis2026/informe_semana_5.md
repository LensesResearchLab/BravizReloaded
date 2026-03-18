# Informe Técnico — Semana 5
## Integración de visualización 3D en Subject Overview

**Proyecto:** BravizReloaded — Plataforma de análisis visual interactivo de datos cerebrales  
**Período:** Semana 5 (17 mar 2026)  
**Desarrolladores:** Juanita (VTK viewer + capa de datos) + Felipe (visualizaciones en la View)  
**Entorno:** Python 3.11, PyQt5 5.15, VTK 9.5.2, nibabel 5.3.3, NumPy 2.0.2, matplotlib 3.9+

---

## Contexto

En las semanas 3–4 se completó la arquitectura modular de Subject Overview (Service, Controller, View) y se verificó que la app arrancaba con datos reales. Sin embargo, la visualización 3D no se había validado en profundidad: superficies FreeSurfer, segmentaciones y la interacción con el visor VTK no se habían probado con el entorno modernizado (VTK 9, NumPy 2.0, PyQt5 moderno).

El objetivo de la semana 5 fue validar y corregir toda la cadena de renderizado 3D dentro de Subject Overview.

### Problema de datos

Los datos completos del proyecto KMC están en un disco duro externo que no está disponible permanentemente. Para poder trabajar sin el disco, se creó un **mini dataset** con un solo paciente (sujeto 330) que permite probar todas las funcionalidades de Subject Overview localmente.

---

## Configuración del mini dataset (paciente 330)

### Script `scripts/setup_mini_dataset.py`

Se creó un script automatizado que reorganiza los datos del paciente 330 (disponibles en `C:\Users\JUANITA\Tesis\330\`) en la estructura de carpetas que el reader `kmc400.py` espera.

**Estructura generada:**

```
C:\Users\JUANITA\Tesis\mini_kmc400\
├── freeSurfer_Tracula\
│   ├── 330\
│   │   ├── surf\           ← superficies (lh.pial, rh.white, etc.)
│   │   ├── mri\            ← volúmenes FreeSurfer
│   │   ├── label\          ← anotaciones corticales
│   │   └── stats\          ← estadísticas por estructura
│   └── FreeSurferColorLUT.txt
├── nii\
│   └── 330\
│       └── MPRAGEmodifiedSENSE.nii.gz  ← MRI T1
├── slicer_models\
│   └── 330\
│       ├── aparc+aseg.nii.gz           ← segmentación volumétrica
│       ├── Left-Hippocampus.vtk        ← modelos 3D individuales
│       ├── Right-Caudate.vtk
│       └── ... (110+ modelos .vtk)
├── tractography_w_cerebellum\
│   └── 330\
│       ├── CaminoTracts.vtk            ← tractografía completa
│       └── fa.nii.gz                   ← mapa FA
└── spm\
    └── 330\                            ← mapas fMRI (parciales)

C:\Users\JUANITA\Tesis\mini_kmc400_dynamic\
└── tabular_data.sqlite                 ← BD con sujeto 330 y variables mínimas
```

**Estrategia de espacio en disco:** El script usa **hardlinks** (archivos) y **junctions** (directorios) en Windows para no duplicar los datos del paciente. El mini dataset ocupa ~0 bytes adicionales.

**Configuración asociada:**

- `braviz/applications/kmc400_hosts.cfg` — se agregó sección `[PCJuanita]` apuntando a `mini_kmc400`
- `braviz/applications/braviz.cfg` — se configuró `project = kmc400` y `default_subject = 330`
- `braviz/readAndFilter/braviz.cfg` — misma configuración

---

## Bugs de migración corregidos

### 1. `braviz/visualization/subject_viewer.py` — `LazyEvaluationOn()` removido en VTK 9

**Problema:** Al activar superficies FreeSurfer (hemisferios), la app crasheaba con:

```
AttributeError: 'vtkCellTreeLocator' object has no attribute 'LazyEvaluationOn'
```

**Causa:** En VTK 8, `vtkCellTreeLocator` tenía un método `LazyEvaluationOn()` que difería la construcción del árbol de búsqueda hasta que fuera necesario. En VTK 9, este comportamiento es el default y el método fue eliminado.

**Línea original:**
```python
locator = vtk.vtkCellTreeLocator()
locator.LazyEvaluationOn()
```

**Corrección:**
```python
locator = vtk.vtkCellTreeLocator()
```

**Archivos afectados:** `subject_viewer.py` (1 ocurrencia), `legacy/mriOneSurf.py` (2 ocurrencias)

---

### 2. `braviz/readAndFilter/surfer_input.py` — Overflow de `uint8` en NumPy 2.0

**Problema:** Al intentar cargar superficies FreeSurfer (`lh.white`, `lh.pial`, etc.), el reader reportaba `Invalid file` a pesar de que los archivos eran válidos.

**Causa:** La función `_fread3()` lee el magic number de 3 bytes del archivo FreeSurfer:

```python
def _fread3(fobj):
    b1, b2, b3 = np.fromfile(fobj, ">u1", 3)
    return (b1 << 16) + (b2 << 8) + b3
```

En NumPy < 2.0, la operación `b1 << 16` con un `numpy.uint8` promovía automáticamente a un tipo más grande. En **NumPy 2.0**, el shift se realiza dentro del tipo `uint8`, causando **overflow silencioso**:

```
b1 = np.uint8(0xFF)
b1 << 16  →  np.uint8(254)   # ¡overflow! debería ser 16711680
```

El magic number resultante era `254` en vez de `16777214`, y el archivo se rechazaba.

**Corrección:**
```python
def _fread3(fobj):
    b1, b2, b3 = np.fromfile(fobj, ">u1", 3).astype(int)
    return (b1 << 16) + (b2 << 8) + b3
```

El `.astype(int)` convierte a enteros nativos de Python antes del shift, evitando el overflow.

---

### 3. `braviz/readAndFilter/surfer_input.py` — Bytes vs strings en geometría FreeSurfer

**Problema:** Después de corregir el magic number, la lectura de superficies seguía fallando al intentar acceder a `geom['cras']`.

**Causa:** El archivo se abre en modo binario (`'rb'`), por lo que `readline()` devuelve `bytes`. En Python 2, `bytes` y `str` eran el mismo tipo. En Python 3, son tipos distintos:

```python
line = fobj.readline().split()
# Python 2: line[0] = 'cras'     (str)
# Python 3: line[0] = b'cras'    (bytes)

geom[line[0]] = tuple(line[2:])
# Clave: b'cras' (bytes)

geom['cras']  # KeyError: 'cras' no es b'cras'
```

**Corrección:**
```python
line = fobj.readline().decode('ascii', errors='replace').split()
geom[line[0]] = tuple(line[2:])
```

El `.decode('ascii')` convierte los bytes a string antes del split.

---

### 4. `braviz/interaction/qt_widgets.py` — `QPalette.background()` eliminado en PyQt5

**Problema:** Al abrir el diálogo de selección de variables, la app crasheaba con:

```
AttributeError: 'QPalette' object has no attribute 'background'. Did you mean: 'Background'?
```

**Causa:** En PyQt5 moderno, `QPalette.background()` fue eliminado. El equivalente es `QPalette.window()`, que devuelve el brush del color de fondo de la ventana.

**Original:**
```python
fig.set_facecolor(palette.background().color().getRgbF()[0:3])
```

**Corrección:**
```python
fig.set_facecolor(palette.window().color().getRgbF()[0:3])
```

**Archivos afectados (4):**
- `braviz/interaction/qt_widgets.py`
- `braviz/visualization/fmri_timeseries.py`
- `braviz/visualization/matplotlib_qt_widget.py`
- `braviz/applications/correlations.py`

---

### 5. `braviz/interaction/qt_widgets.py` — `FigureCanvas.pick()` eliminado en matplotlib moderno

**Problema:** Al mover el mouse sobre gráficos matplotlib embebidos, la app crasheaba con:

```
AttributeError: 'MatplotWidget' object has no attribute 'pick'
```

**Causa:** En matplotlib antiguo, `FigureCanvas` tenía un método `pick()` que disparaba un pick event sobre los artistas bajo el cursor. En matplotlib moderno este método fue eliminado.

**Original:**
```python
def mouse_move_event_handler(self, event):
    legend = self.axes.get_legend()
    if (legend is not None) and (legend.legendPatch.contains(event)[0] == 1):
        pass
    else:
        self.pick(event)
```

**Corrección:**
```python
def mouse_move_event_handler(self, event):
    legend = self.axes.get_legend()
    if (legend is not None) and (legend.legendPatch.contains(event)[0] == 1):
        return
    if event.inaxes is not None:
        for artist in event.inaxes.get_children():
            if artist.get_picker():
                cont, _ = artist.contains(event)
                if cont:
                    self.figure.canvas.callbacks.process('pick_event',
                        matplotlib.backend_bases.PickEvent('pick_event', self, event, artist))
                    return
```

Se recorre manualmente los artistas del eje, se verifica si alguno es pickable y contiene el evento, y se dispara el `pick_event` a través del sistema de callbacks de matplotlib.

---

### 6. `braviz/interaction/qt_structures_model.py` — `self.emit(QtCore.SIGNAL(...))` de PyQt4

**Problema:** Al seleccionar una estructura en el árbol de segmentaciones, la app crasheaba con:

```
AttributeError: 'StructureTreeModel' object has no attribute 'emit'
```

**Causa:** La sintaxis `self.emit(QtCore.SIGNAL("DataChanged(...)"), ...)` es la API de señales de PyQt4. En PyQt5, las señales se emiten directamente: `self.dataChanged.emit(...)`. El código tenía ambas llamadas (la nueva y la vieja), pero la vieja crasheaba.

**Original (3 ocurrencias):**
```python
self.dataChanged.emit(QModelIndex, QModelIndex)   # ← PyQt5 (correcto)
self.emit(
    QtCore.SIGNAL("DataChanged(QModelIndex,QModelIndex)"), QModelIndex, QModelIndex)  # ← PyQt4 (crash)
```

**Corrección:** Se eliminaron las 3 llamadas a `self.emit(QtCore.SIGNAL(...))`, dejando solo las llamadas PyQt5 que ya existían. En el caso de `__notify_children`, donde solo existía la versión PyQt4, se reemplazó por la versión PyQt5:

```python
self.dataChanged.emit(first_index, last_index)
```

---

### 7. `braviz/readAndFilter/kmc_abstract.py` — `KeyError` en lookup de color FreeSurfer

**Problema:** Al seleccionar ciertas estructuras en el árbol de segmentaciones, la app crasheaba con:

```
KeyError: 'non-WM-hypointensities'
```

**Causa:** El diccionario de colores FreeSurfer (`_free_surfer_lut`) se construye a partir de `FreeSurferColorLUT.txt`. Si una estructura tiene un modelo 3D (`.vtk`) pero su nombre no está en la LUT, el acceso directo `colors[name]` lanza `KeyError`.

**Original:**
```python
colors = self._free_surfer_lut
if name.endswith('-SPHARM'):
    return colors[name[:-7]]
else:
    return colors[name]
```

**Corrección:**
```python
colors = self._free_surfer_lut
lookup_name = name[:-7] if name.endswith('-SPHARM') else name
color = colors.get(lookup_name)
if color is None:
    log = logging.getLogger(__name__)
    log.warning("No color found for '%s', using default gray", lookup_name)
    color = (0.6, 0.6, 0.6, 0.0)
return color
```

Se usa `.get()` con un color gris por defecto. La estructura se renderiza en gris en vez de crashear la app. Con los datos completos del disco duro (LUT oficial de 1266+ entradas), este fallback nunca debería activarse.

---

### 8. `braviz/applications/subject_overview/app.py` — Ventana de errores VTK

**Problema:** Al iniciar la app, se abría una segunda ventana titulada "vtkOutputWindow" que mostraba warnings internos de VTK sobre `vtkOutlineFilter`.

**Causa:** VTK 9 abre por defecto una ventana emergente para mostrar errores y warnings. Los mensajes `Input port 0 of algorithm vtkOutlineFilter has 0 connections but is not optional` son warnings inofensivos que ocurren antes de que se carguen datos en el pipeline.

**Corrección:**
```python
vtk.vtkObject.GlobalWarningDisplayOff()
```

Se agregó esta línea al inicio de `run()` para desactivar la ventana emergente. Los warnings siguen apareciendo en la terminal para debug.

---

### 9. `braviz/utilities.py` — Subprocesos sin `PYTHONPATH`

**Problema:** Al lanzar diálogos que se ejecutan como subprocesos (ej: selección de muestra), fallaban con:

```
ModuleNotFoundError: No module named 'braviz'
```

**Causa:** `braviz` no está instalado como paquete pip (`pip install -e .`). Funciona cuando se ejecuta desde el directorio `BravizReloaded/` porque Python agrega el directorio actual a `sys.path`. Pero `launch_sub_process()` usa `subprocess.Popen`, y el subproceso hijo no hereda `sys.path`.

**Original:**
```python
def launch_sub_process(*args, **kwargs):
    global _collect_processes_timer
    p = subprocess.Popen(*args, **kwargs)
```

**Corrección:**
```python
def launch_sub_process(*args, **kwargs):
    import sys
    global _collect_processes_timer
    if 'env' not in kwargs:
        env = os.environ.copy()
        env['PYTHONPATH'] = os.pathsep.join(sys.path)
        kwargs['env'] = env
    p = subprocess.Popen(*args, **kwargs)
```

Se propaga el `sys.path` actual al subproceso vía la variable de entorno `PYTHONPATH`.

---

## Resumen de archivos modificados

| Archivo | Problema corregido |
|---|---|
| `braviz/visualization/subject_viewer.py` | `LazyEvaluationOn()` removido en VTK 9 |
| `braviz/readAndFilter/surfer_input.py` | Overflow `uint8` en NumPy 2.0 + bytes vs strings en Python 3 |
| `braviz/interaction/qt_widgets.py` | `QPalette.background()` + `FigureCanvas.pick()` eliminados |
| `braviz/visualization/fmri_timeseries.py` | `QPalette.background()` → `window()` |
| `braviz/visualization/matplotlib_qt_widget.py` | `QPalette.background()` → `window()` |
| `braviz/applications/correlations.py` | `QPalette.background()` → `window()` |
| `braviz/interaction/qt_structures_model.py` | `self.emit(QtCore.SIGNAL(...))` de PyQt4 |
| `braviz/readAndFilter/kmc_abstract.py` | `KeyError` en lookup de color FreeSurfer |
| `braviz/applications/subject_overview/app.py` | Ventana VTK output + import vtk |
| `braviz/utilities.py` | `PYTHONPATH` para subprocesos |
| `braviz/applications/legacy/mriOneSurf.py` | `LazyEvaluationOn()` removido en VTK 9 |

### Archivos creados

| Archivo | Descripción |
|---|---|
| `scripts/setup_mini_dataset.py` | Script para crear mini dataset con paciente 330 |
| `.gitignore` | Exclusiones de Git (`.pyc`, `__pycache__`, `mini_kmc400/`, etc.) |

### Archivos de configuración modificados

| Archivo | Cambio |
|---|---|
| `braviz/applications/kmc400_hosts.cfg` | Sección `[PCJuanita]` con rutas al mini dataset |
| `braviz/applications/braviz.cfg` | `project = kmc400`, `default_subject = 330` |
| `braviz/readAndFilter/braviz.cfg` | `project = kmc400`, `default_subject = 330` |

---

## Resultado verificado

Con el mini dataset del paciente 330:

- **MRI T1**: Se renderiza correctamente en el visor 3D (vista axial, coronal, sagital)
- **Superficies FreeSurfer**: Ambos hemisferios (left/right), superficies white y pial, con escalares de curvatura y barra de color
- **Segmentaciones**: El árbol de estructuras se construye correctamente. Se pueden seleccionar estructuras individuales (Base, Corpus Callosum, Left Hemisphere, Right Hemisphere) y se renderizan como modelos 3D
- **Navegación**: Cambio de modalidad (MRI, Surfaces, Segmentation) desde las pestañas de la UI
- **Sin crashes**: La app se mantiene estable durante la exploración de todas las funcionalidades

**Modalidades no disponibles** (por limitaciones del paciente 330, no por bugs):
- T2 (`eT2WTSEPEBCLEAR.nii.gz`) — el paciente no tiene esta modalidad
- FLAIR (`eFLAIRLongTRSENSE.nii.gz`) — el paciente no tiene esta modalidad
- DTI — datos parciales
- fMRI — mapa SPM parcial (`spmT_0001.hdr` incompleto)

Estas ausencias se manejan correctamente: la app muestra un warning en la barra de estado y continúa funcionando.

---

## Entregable de Semana 5

> **Definido en el plan:** "Subject Overview muestra visualización 3D del cerebro de un sujeto y permite navegar entre sujetos."

**Estado: Cumplido.** Subject Overview muestra visualización 3D del cerebro (MRI, superficies, segmentaciones) del sujeto 330. La navegación entre sujetos está implementada pero limitada a un solo sujeto por las restricciones del mini dataset.

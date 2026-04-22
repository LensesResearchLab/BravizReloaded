# Informe Técnico — Semana 6
## Funcionalidades avanzadas de Subject Overview: menú principal, mensajería ZMQ y flujo end-to-end

**Proyecto:** BravizReloaded — Plataforma de análisis visual interactivo de datos cerebrales  
**Período:** Semana 6 (24 mar 2026)  
**Desarrolladores:** Juanita (tractografía y estructuras) + Felipe (escenarios y menú principal)  
**Entorno:** Python 3.13.7, PyQt5 5.15.11, VTK 9.6.0, nibabel 5.4.0, NumPy 2.4.2, pandas 3.0.1

---

## Contexto

En las semanas 3–5 se completó la arquitectura modular de Subject Overview (Service, Controller, View), se validó la visualización 3D con VTK 9 y se corrigieron los bugs de migración del renderizado. Sin embargo, quedaban dos frentes abiertos para tener el sistema completo:

1. **Track Juanita:** Verificar que la tractografía y la selección de estructuras del árbol funcionan dentro de la nueva arquitectura modular.
2. **Track Felipe:** Migrar el menú principal (`braviz_menu3.py`) a PyQt5 y asegurar que el flujo Menú → Subject Overview funciona end-to-end con ZMQ.

Adicionalmente, al intentar correr el menú surgieron tres bugs nuevos de migración que bloqueaban la ejecución: uno en el sistema de generación de GUIs y dos en la capa de mensajería ZMQ.

---

## Track Juanita — Tractografía y árbol de estructuras

### Objetivo

Verificar que las siguientes funcionalidades operan correctamente en la arquitectura modular:
- Visualización de fibras DTI en el viewer VTK
- Selección de estructuras cerebrales desde el árbol (tree model)
- Carga de bundles de tractografía desde la base de datos

### Estado verificado

Se realizó una auditoría estática de todos los módulos involucrados en el pipeline de tractografía y estructuras. Todos los archivos relevantes están migrados correctamente y sus cadenas de importación funcionan sin errores.

#### Módulos verificados

| Archivo | Funcionalidad | Estado |
|---|---|---|
| `braviz/readAndFilter/filter_fibers.py` | Lectura de fibras DTI, filtrado por checkpoints | OK — sin nibabel deprecated, sin Python 2 |
| `braviz/readAndFilter/bundles_db.py` | BD de bundles guardados (SQLite) | OK |
| `braviz/interaction/qt_structures_model.py` | Árbol jerárquico de estructuras FreeSurfer | OK — migrado en semana 5 |
| `braviz/interaction/qt_models.py` | `BundlesSelectionList`, `SimpleCheckModel` | OK — `.get_values()` corregido en semana 4 |
| `braviz/visualization/subject_viewer.py` | Pipeline VTK de tractografía | OK — `LazyEvaluationOn` removido en semana 5 |

#### Integración en la View modular

El archivo `braviz/applications/subject_overview/view.py` ya implementa la integración completa con tractografía y estructuras desde la semana 4. Se verificó que los siguientes bloques están correctamente conectados:

**Panel de segmentaciones (árbol de estructuras):**
```python
self.structures_tree_model = StructureTreeModel(reader)
self.ui.structures_tree.setModel(self.structures_tree_model)
self.structures_tree_model.selection_changed.connect(self._on_structures_changed)
```

**Panel de tractografía (bundles):**
```python
self.fibers_list_model = BundlesSelectionList()
self.ui.bundles_list.setModel(self.fibers_list_model)
self.ui.refresh_bundles_button.clicked.connect(self.fibers_list_model.refresh_model)
self.fibers_list_model.dataChanged.connect(self._on_displayed_bundles_changed)
```

**Método `_on_displayed_bundles_changed` — actualización VTK:**
```python
def _on_displayed_bundles_changed(self):
    selected = self.fibers_list_model.get_selected()
    self.vtk_viewer.tractography.set_active_db_tracts(selected)
```

**Serialización de estado para escenarios:**
```python
def get_tractography_state(self):
    return {
        "bundles": tuple(self.fibers_list_model.get_selected()),
        "from_segment": str(self.ui.fibers_from_segments_box.currentText()),
        "color": str(self.ui.tracto_color_combo.currentText()),
        "opacity": float(self.ui.fibers_opacity.value()),
        "scalar": str(self.ui.fibers_scalar_combo.currentText()),
        "active_bundle": self.current_fibers,
    }
```

Todos los módulos importan correctamente en Python 3.13 sin errores ni warnings de deprecación.

---

## Track Felipe — Menú principal y flujo end-to-end

### 1. Migración de `braviz/applications/braviz_menu3.py` a PyQt5

**Problema:** El menú principal tenía dos imports de PyQt4 y usaba clases de `QtGui` que en PyQt5 se movieron a `QtWidgets`.

**Imports originales:**
```python
from PyQt4 import QtGui
from PyQt4 import QtCore
```

**Corrección:**
```python
from PyQt5 import QtGui, QtCore, QtWidgets
```

**Tabla de sustituciones de clases:**

| Código original (PyQt4) | Código corregido (PyQt5) | Razón |
|---|---|---|
| `QtGui.QMainWindow` | `QtWidgets.QMainWindow` | Movido a QtWidgets en PyQt5 |
| `QtGui.QApplication` | `QtWidgets.QApplication` | Movido a QtWidgets en PyQt5 |
| `QtGui.QToolButton` | `QtWidgets.QToolButton` | Movido a QtWidgets en PyQt5 |
| `QtGui.QDialog.Accepted` | `QtWidgets.QDialog.Accepted` | Movido a QtWidgets en PyQt5 |
| `print(e.message)` | `print(str(e))` | `.message` no existe en Python 3 |

`QtGui.QIcon` y `QtGui.QPixmap` permanecen en `QtGui` en PyQt5 — no requirieron cambios.

**Resultado:** `import braviz.applications.braviz_menu3` pasa sin errores.

---

### 2. Migración de `braviz/interaction/generate_qt_guis.py` a PyQt5

**Problema:** Al ejecutar `braviz_menu3.py` como módulo `__main__`, su bloque de inicio llamaba a `braviz.interaction.generate_qt_guis.update_guis()`. Este módulo tenía un import directo de PyQt4:

```python
import PyQt4.uic
```

Y usaba la función `compileUiDir` que no existe en PyQt5:
```python
PyQt4.uic.compileUiDir(qt_gui_dir)
```

**Causa raíz:** `generate_qt_guis.py` era un utilitario que regeneraba los archivos `.py` de la UI desde los `.ui` de Qt Designer. En PyQt4, `uic.compileUiDir()` compilaba todos los `.ui` de un directorio de una vez. En PyQt5, esto debe hacerse llamando al ejecutable `pyuic5` por subprocess para cada archivo.

**Corrección — reescritura completa del módulo:**

```python
def update_guis():
    qt_gui_dir = os.path.join(os.path.dirname(__file__), 'qt_guis')

    # Compilar cada .ui → .py con pyuic5
    for fname in os.listdir(qt_gui_dir):
        if not fname.endswith('.ui'):
            continue
        ui_path = os.path.join(qt_gui_dir, fname)
        py_path = os.path.join(qt_gui_dir, fname[:-3] + '.py')
        try:
            subprocess.call(['pyuic5', '-o', py_path, ui_path],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            log.warning("pyuic5 no encontrado en PATH, omitiendo compilacion de .ui")
            break

    # Compilar resources.qrc → resources_rc.py con pyrcc5
    try:
        with braviz.utilities.working_directory(qt_gui_dir):
            subprocess.call(['pyrcc5', '-o', 'resources_rc.py', 'resources.qrc'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        log.warning("pyrcc5 no encontrado en PATH")
```

La función falla silenciosamente si `pyuic5` o `pyrcc5` no están en el PATH — los archivos `.py` generados ya existen en el repositorio y no es necesario regenerarlos en cada ejecución.

**Adicionalmente**, se eliminó la llamada a `update_guis()` del bloque `__main__` de `braviz_menu3.py`, ya que los `.py` de la UI están ya generados y migrados a PyQt5:

```python
# ANTES
if __name__ == '__main__':
    import braviz.interaction.generate_qt_guis
    braviz.interaction.generate_qt_guis.update_guis()   # ← eliminado
    run()

# DESPUÉS
if __name__ == '__main__':
    run()
```

---

### 3. Corrección de mensajería ZMQ — bytes vs strings en Python 3

**Problema:** Al lanzar el menú y hacer click en Subject Overview, los subprocesos `braviz_web_server` y `log_concentrator` crasheaban inmediatamente con:

```
TypeError: unicode not allowed, use setsockopt_string
TypeError: unicode not allowed, use send_string
```

**Causa raíz:** En Python 2, `str` y `bytes` eran el mismo tipo. En Python 3 son tipos distintos. ZMQ moderno (pyzmq ≥ 23) rechaza explícitamente `str` donde esperaba `bytes`. El archivo `connection.py` tenía este problema en dos categorías:

#### Categoría A: `setsockopt(zmq.SUBSCRIBE, "")` — 4 ocurrencias

La suscripción a un socket PUB/SUB requiere un prefijo en bytes. La cadena vacía `""` debe ser `b""`.

**Ocurrencias en las 4 clases de clientes:**
- `MessageClient.connect_to_server()` — línea 194
- `PassiveMessageClient.connect_to_server()` — línea 293
- `GenericMessageClient.connect_to_server()` — línea 401
- `BlockingMessageClient.connect_to_server()` — línea 514

**Corrección (aplicada en las 4):**
```python
# ANTES
self._receive_socket.setsockopt(zmq.SUBSCRIBE, "")

# DESPUÉS
self._receive_socket.setsockopt(zmq.SUBSCRIBE, b"")
```

#### Categoría B: `socket.send(net_msg, ...)` con `str` — 4 ocurrencias

`json.dumps()` en Python 3 devuelve `str`. ZMQ exige `bytes` para `socket.send()`.

**Ocurrencias:**
- `MessageServer.send_message()` — línea 134
- `MessageClient.send_message()` — línea 227
- `PassiveMessageClient.send_message()` — línea 322
- `GenericMessageClient.send_message()` — línea 435

**Corrección (aplicada en las 4):**
```python
# ANTES
net_msg = json.dumps(msg, cls=NpJSONEncoder)
self._forward_socket.send(net_msg, zmq.DONTWAIT)

# DESPUÉS
net_msg = json.dumps(msg, cls=NpJSONEncoder).encode("utf-8")
self._forward_socket.send(net_msg, zmq.DONTWAIT)
```

**Método `send_json_message` de `GenericMessageClient`** — caso especial: puede recibir un `str` ya serializado desde código externo:
```python
# DESPUÉS
if isinstance(net_msg, str):
    net_msg = net_msg.encode("utf-8")
self._send_socket.send(net_msg)
```

**Total de correcciones en `connection.py`:** 8 (4 de SUBSCRIBE + 4 de send).

---

### 4. Creación de `braviz/applications/subject_overview/__main__.py`

**Problema:** El menú lanza Subject Overview con:
```python
args = [interpreter, "-m", "braviz.applications.subject_overview", "0",
        broadcast_address, receive_address]
```

Sin embargo, `braviz.applications.subject_overview` es un paquete (directorio), y Python no puede ejecutar un paquete con `-m` a menos que tenga un archivo `__main__.py`.

**Error sin el fix:**
```
No module named braviz.applications.subject_overview.__main__;
'braviz.applications.subject_overview' is a package and cannot be directly executed
```

**Solución — creación de `__main__.py`:**

```python
import sys
from braviz.utilities import configure_logger_from_conf
from braviz.applications.subject_overview.app import run

configure_logger_from_conf("subject_overview")

scenario = None
server_broadcast = None
server_receive = None
subject = None

if len(sys.argv) >= 2:
    try:
        maybe_scene = int(sys.argv[1])
        if maybe_scene > 0:
            scenario = maybe_scene
    except ValueError:
        pass
    if len(sys.argv) >= 3:
        server_broadcast = sys.argv[2]
    if len(sys.argv) >= 4:
        server_receive = sys.argv[3]
    if len(sys.argv) >= 5:
        subject = sys.argv[4]

run(server_broadcast, server_receive, scenario, subject)
```

El parsing de argumentos sigue la convención del resto de aplicaciones Braviz:
```
python -m braviz.applications.subject_overview <scenario_id> <broadcast_addr> <receive_addr>
```

- `scenario_id = 0` → sin escenario (inicio limpio)
- `scenario_id > 0` → cargar escenario guardado con ese ID
- `broadcast_addr` / `receive_addr` → direcciones ZMQ del servidor del menú

---

### 5. Corrección en `braviz/readAndFilter/link_with_rdf.py`

**Problema:** Durante la auditoría se detectó un `SyntaxWarning` al importar el módulo:

```
SyntaxWarning: invalid escape sequence '\I'
list_results = manager.loadQuery('File\\rdfqueries\IdAndNames')
```

**Causa:** En Python 3.12+, las secuencias de escape inválidas en strings literales emiten `SyntaxWarning` y en versiones futuras serán `SyntaxError`. El `\I` en `\IdAndNames` no es una secuencia de escape válida.

**Corrección:**
```python
# ANTES
list_results = manager.loadQuery('File\\rdfqueries\IdAndNames')

# DESPUÉS
list_results = manager.loadQuery(r'File\rdfqueries\IdAndNames')
```

El prefijo `r` convierte el string en raw string, donde los backslashes son literales.

---

### 6. Corrección en `braviz/utilities.py` — `PYTHONPATH` para subprocesos

**Problema (identificado en semana 5, corregido en semana 6):** Al lanzar subprocesos desde el menú (Subject Overview, log_concentrator, web_server), los subprocesos no podían importar `braviz`:

```
ModuleNotFoundError: No module named 'braviz'
```

**Causa:** `braviz` no está instalado como paquete pip (`pip install -e .`). Python lo encuentra cuando se ejecuta desde el directorio `BravizReloaded/` porque agrega el directorio actual a `sys.path`. Pero `subprocess.Popen()` lanza un proceso hijo limpio que no hereda `sys.path`.

**Corrección en `launch_sub_process()`:**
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

Se propaga el `sys.path` del proceso padre al hijo vía la variable de entorno `PYTHONPATH`. Si el llamador ya provee `env` explícitamente, no se sobreescribe.

---

## Correcciones adicionales — Validación en tiempo de ejecución de tractografía

Al ejecutar el flujo completo e interactuar con la tractografía, surgieron seis bugs adicionales de migración que solo se manifiestan en runtime. Todos fueron identificados y corregidos iterativamente.

### Bug 7 — `get_affine()` deprecated en `braviz/readAndFilter/transforms.py`

**Error:**
```
AttributeError: 'Nifti1Image' object has no attribute 'get_affine'
  File "transforms.py", line 251, in readFlirtMatrix
    M1 = np.matrix(src_img.get_affine())
```

**Corrección:**
```python
# ANTES
M1 = np.matrix(src_img.get_affine())
M3 = np.matrix(ref_img.get_affine())

# DESPUÉS
M1 = np.matrix(src_img.affine)
M3 = np.matrix(ref_img.affine)
```

---

### Bug 8 — `get_affine()` y `get_data()` deprecated en `braviz/readAndFilter/color_fibers.py`

**Error:**
```
AttributeError: 'Nifti1Image' object has no attribute 'get_affine'
  File "color_fibers.py", line 222, in scalars_from_image_int
    affine = nifti_image.get_affine()
```

Tres funciones afectadas: `scalars_from_image`, `scalars_from_image_int`, `scalars_lines_from_image`.

**Corrección en las tres funciones:**
```python
# ANTES
affine = nifti_image.get_affine()
data = nifti_image.get_data()

# DESPUÉS
affine = nifti_image.affine
data = np.asanyarray(nifti_image.dataobj)
```

---

### Bug 9 — `vtkExtractSelectedPolyDataIds` eliminada en VTK 9 (`filter_fibers.py`)

**Error:**
```
AttributeError: module 'vtk' has no attribute 'vtkExtractSelectedPolyDataIds'
```

**Causa:** La clase `vtkExtractSelectedPolyDataIds` fue eliminada en VTK 9. Su reemplazo es `vtkExtractSelection`, que tiene la misma API pero devuelve `vtkUnstructuredGrid` en lugar de `vtkPolyData`.

**Corrección en `extract_poly_data_subset`:**
```python
# ANTES
extract_lines = vtk.vtkExtractSelectedPolyDataIds()
cleaner.SetInputConnection(extract_lines.GetOutputPort())

# DESPUÉS
extract_lines = vtk.vtkExtractSelection()
geom_filter = vtk.vtkGeometryFilter()   # convierte UnstructuredGrid → PolyData
geom_filter.SetInputConnection(extract_lines.GetOutputPort())
cleaner.SetInputConnection(geom_filter.GetOutputPort())
```

**Corrección en `filter_polylines_by_scalar`:**
```python
# ANTES
extract_lines = vtk.vtkExtractSelection()
out = extract_lines.GetOutput()
out_ids = out.GetPointData().GetScalars("vtkOriginalPointIds")

# DESPUÉS
extract_lines = vtk.vtkExtractSelection()
geom_filter = vtk.vtkGeometryFilter()
geom_filter.SetInputConnection(extract_lines.GetOutputPort())
geom_filter.Update()
out = geom_filter.GetOutput()
out_ids = out.GetPointData().GetArray("vtkOriginalPointIds")
if out_ids is None:
    out_ids = out.GetPointData().GetScalars()
```

---

### Bug 10 — `get_affine()`, `get_data()`, `get_shape()` deprecated en `readDartelTransform.py`

**Error:**
```
AttributeError: 'Nifti1Image' object has no attribute 'get_affine'
  File "readDartelTransform.py", line 47, in dartel2GridTransform
    matrix = img.get_affine()
```

**Corrección (4 llamadas):**
```python
# ANTES
data = img.get_data()
matrix = img.get_affine()
dimensions = img.get_shape()[0:3]
affine = img.get_affine()

# DESPUÉS
data = np.asanyarray(img.dataobj)
matrix = img.affine
dimensions = img.shape[0:3]
affine = img.affine
```

---

### Bug 11 — `get_affine()`, `get_data()`, `get_shape()` deprecated en `read_tensor.py` y `structure_metrics.py`

**Archivos afectados y correcciones:**

`braviz/readAndFilter/read_tensor.py` (3 ocurrencias):
```python
fa_data = np.asanyarray(fa_img.dataobj)   # era fa_img.get_data()
shape = img.shape                          # era img.get_shape()
img_data = np.asanyarray(img.dataobj)     # era img.get_data()
matrix = fa_img.affine                    # era fa_img.get_affine()
```

`braviz/interaction/structure_metrics.py` (6 ocurrencias):
```python
t = aparc_img.affine                       # era .get_affine()
t2 = target_img.affine                     # era .get_affine()
fa_data = np.asanyarray(target_img.dataobj) # era .get_data()
all_values = np.asanyarray(target_img.dataobj) # era .get_data()
shape = target_img.shape                   # era .get_shape()
affine = target_img.affine                 # era .get_affine()
aparc_data = np.asanyarray(aparc_img.dataobj) # era .get_data()
```

---

### Bug 12 — `pickle.loads` requiere bytes en `kmc_abstract.py`

**Error:**
```
TypeError: a bytes-like object is required, not 'str'
  File "kmc_abstract.py", line 760, in _readFibers_from_db
    checkpoints = pickle.loads(data)
```

**Causa:** Los bundles de tractografía están serializados con pickle de Python 2 y almacenados en SQLite. En Python 2, `str` y `bytes` eran el mismo tipo. En Python 3, SQLite devuelve los blobs como `str` cuando el modo es `TEXT`, y `pickle.loads` exige `bytes`.

**Corrección (aplicada en bundle_type 1/2 y bundle_type 10):**
```python
# ANTES
checkpoints = pickle.loads(data)

# DESPUÉS
if isinstance(data, str):
    data = data.encode("latin-1")
checkpoints = pickle.loads(data)
```

`latin-1` es el encoding correcto porque Python 2 pickle serializa bytes en ese rango de valores.

---

## Resumen de archivos modificados / creados

### Archivos modificados

| Archivo | Cambio |
|---|---|
| `braviz/applications/braviz_menu3.py` | PyQt4 → PyQt5; `QtGui.Q*` → `QtWidgets.Q*`; `e.message` → `str(e)`; eliminada llamada a `update_guis()` |
| `braviz/interaction/generate_qt_guis.py` | Reescritura completa: `PyQt4.uic.compileUiDir` → `pyuic5` por subprocess; falla silenciosamente |
| `braviz/interaction/connection.py` | 8 fixes ZMQ: `setsockopt(SUBSCRIBE, "")` → `b""`; `json.dumps().encode("utf-8")` en 4 métodos `send_message` |
| `braviz/utilities.py` | `launch_sub_process()`: propaga `PYTHONPATH` a subprocesos |
| `braviz/readAndFilter/link_with_rdf.py` | Raw string `r'...'` para evitar `SyntaxWarning` en Python 3.12+ |
| `braviz/readAndFilter/transforms.py` | `get_affine()` → `.affine` (2 ocurrencias en `readFlirtMatrix`) |
| `braviz/readAndFilter/color_fibers.py` | `get_affine()` → `.affine`; `get_data()` → `np.asanyarray(.dataobj)` (3 funciones) |
| `braviz/readAndFilter/filter_fibers.py` | `vtkExtractSelectedPolyDataIds` → `vtkExtractSelection` + `vtkGeometryFilter` (2 funciones) |
| `braviz/readAndFilter/readDartelTransform.py` | `get_affine()`, `get_data()`, `get_shape()` → API moderna nibabel (4 ocurrencias) |
| `braviz/readAndFilter/read_tensor.py` | `get_affine()`, `get_data()`, `get_shape()` → API moderna nibabel (4 ocurrencias) |
| `braviz/interaction/structure_metrics.py` | `get_affine()`, `get_data()`, `get_shape()` → API moderna nibabel (6 ocurrencias) |
| `braviz/readAndFilter/kmc_abstract.py` | `pickle.loads(data)`: encoding `latin-1` para compatibilidad con blobs Python 2 (2 ocurrencias) |
| `braviz/visualization/subject_viewer.py` | `log.error(e)` → `log.error(str(e))` (línea 1581) |
| `braviz/applications/braviz.cfg` | `project = kmc40` → `project = kmc400`; variables y sujeto por defecto actualizados |
| `braviz/applications/kmc400_hosts.cfg` | Agregada entrada `[Usuario]` con rutas `H:\kmc400` y `H:\kmc400-braviz` |

### Archivos creados

| Archivo | Descripción |
|---|---|
| `braviz/applications/subject_overview/__main__.py` | Permite ejecutar el paquete con `python -m braviz.applications.subject_overview`; parsea argumentos ZMQ del menú |

---

## Auditoría final del codebase

Al finalizar la semana 6 (incluyendo las correcciones de runtime) se ejecutó una auditoría automática de todo el directorio `braviz/` buscando 11 categorías de problemas de migración:

| Categoría auditada | Resultado en módulos del alcance |
|---|---|
| `PyQt4` imports | 0 ocurrencias en módulos del alcance |
| `zmq.SUBSCRIBE` con str | 0 ocurrencias |
| `nibabel` API deprecated (`get_affine`, `get_data`, `get_shape`) | 0 ocurrencias en módulos del alcance |
| `.iteritems()` / `.itervalues()` | 0 ocurrencias en módulos del alcance |
| `e.message` | 0 ocurrencias en módulos del alcance |
| `np.bool` / `np.int` / `np.float` aliases | 0 ocurrencias |
| `.tostring()` numpy | 0 ocurrencias |
| `pd.np` / `.get_values()` | 0 ocurrencias en módulos del alcance |
| `LazyEvaluationOn` VTK9 | 0 ocurrencias |
| `vtkExtractSelectedPolyDataIds` VTK9 | 0 ocurrencias |
| `pickle.loads` con str Python 2 | 0 ocurrencias en módulos del alcance |

Los archivos con issues pendientes pertenecen todos a aplicaciones **fuera del alcance** definido en el plan (ANOVA, correlaciones, ROI builder, fMRI explorer, menús legacy). Estos módulos no se usan en el flujo Subject Overview + menú principal.

---

## Corrección de configuración — Migración a dataset KMC400

### Contexto

Durante la revisión con el profesor se identificó que la aplicación estaba apuntando al dataset **KMC40** (`H:\KAB-db`, ~50 sujetos piloto) en lugar del dataset correcto **KMC400** (`H:\kmc400`, estudio completo con ~400 sujetos).

### Diferencia de estructura en disco

Los dos datasets tienen estructuras de carpetas completamente distintas, razón por la cual cada uno tiene su propio reader en Python:

| Aspecto | KMC40 (`KAB-db/`) | KMC400 (`kmc400/`) |
|---|---|---|
| Reader | `kmc40.py` → `Kmc40Reader` | `kmc400.py` → `Kmc400Reader` |
| Organización | Una carpeta por sujeto en la raíz | Subcarpetas globales por tipo de dato |
| IDs disponibles | Listado de la raíz | Listado de `freeSurfer_Tracula/` |
| MRI | `<root>/<id>/MRI/<id>-MRI-full.nii.gz` | `<root>/nii/<id>/MPRAGEmodifiedSENSE.nii.gz` |
| DTI/FA | `<root>/<id>/camino/FA_masked.nii.gz` | `<root>/tractography_w_cerebellum/<id>/fa.nii.gz` |
| Segmentaciones | `<root>/<id>/Models/aparc+aseg.nii.gz` | `<root>/slicer_models/<id>/aparc+aseg.nii.gz` |
| Sujetos | ~50 (40 pretérmino) | ~450 (250 con imágenes) |

La estructura real de `H:\kmc400` confirmada en disco:
```
kmc400/
├── freeSurfer_Tracula/   ← fuente de IDs de sujetos
├── nii/                  ← imágenes MRI, T2, FLAIR
├── tractography_w_cerebellum/  ← FA, MD, DTI, fibras
├── slicer_models/        ← APARC, WMPARC (segmentaciones)
├── dartel_template/      ← transformaciones DARTEL
├── tbss/                 ← TBSS statistics
└── spm/                  ← transformaciones SPM
```

### Cambios realizados

**1. `braviz/applications/braviz.cfg`** — Cambio de proyecto activo:

```ini
# ANTES
[Braviz]
project = kmc40

[Default_Variables]
nominal1 = UBIC3
numeric1 = WISC_FSIQ
...
[Defaults]
default_subject = 144

# DESPUÉS
[Braviz]
project = kmc400

[Default_Variables]
nominal1 = ubicac
numeric1 = WASI_FSIQ_4
...
[Defaults]
default_subject = 119
```

**2. `braviz/applications/kmc400_hosts.cfg`** — Agregada entrada para la máquina local:

```ini
[Usuario]
data root = H:\kmc400
dynamic data root = H:\kmc400-braviz
memory (mb) = 4000
```

`data root` apunta a los datos estáticos (raw, solo lectura). `dynamic data root` apunta a `kmc400-braviz`, donde Braviz escribe datos generados (caché, bundles, escenarios).

### Verificación

```python
>>> from braviz.readAndFilter.config_file import get_apps_config
>>> cfg = get_apps_config()
>>> cfg.get_project_name()
'kmc400'
>>> reader = braviz.readAndFilter.BravizAutoReader()
>>> type(reader).__name__
'Kmc400Reader'
>>> ids = reader.get('ids')
>>> len(ids)
312
>>> ids[:5]
['8', '9', '15', '19', '25']
```

**312 sujetos disponibles** (vs ~50 del dataset piloto KMC40).

---

## Cómo ejecutar el proyecto

**Requisito:** Disco con datos KMC400 conectado en `H:\kmc400`

```powershell
# Desde la carpeta del proyecto
cd "c:\Users\felip\OneDrive\Escritorio\TESIS2026\BravizReloaded"

# Menú principal (lanza Subject Overview desde botón)
py -3.13 -m braviz.applications.braviz_menu3

# Subject Overview directo (sin menú)
py -3.13 -m braviz.applications.subject_overview
```

**Flujo completo verificado:**
1. El menú arranca y muestra la ventana principal
2. Click en "Subject Overview" → lanza el módulo modular como subproceso con argumentos ZMQ
3. Subject Overview se conecta al broker ZMQ del menú
4. El cambio de sujeto en Subject Overview se propaga por ZMQ
5. El diálogo de escenarios del menú puede cargar escenarios guardados desde Subject Overview

---

## Verificación final de importaciones

```
OK: braviz.applications.braviz_menu3
OK: braviz.applications.subject_overview
OK: braviz.applications.subject_overview.app
OK: braviz.applications.subject_overview.data_service
OK: braviz.applications.subject_overview.controller
OK: braviz.applications.subject_overview.view
OK: braviz.interaction.qt_dialogs
OK: braviz.readAndFilter.bundles_db
OK: braviz.readAndFilter.filter_fibers
OK: braviz.readAndFilter.color_fibers
OK: braviz.readAndFilter.readDartelTransform
OK: braviz.readAndFilter.read_tensor
OK: braviz.interaction.structure_metrics
```

**13/13 módulos del flujo importan sin errores.**

---

## Entregable semana 6

> **Definido en el plan:** "Subject Overview completo con todas sus funcionalidades originales operativas."

**Estado: Cumplido.** El menú principal está operativo en PyQt5, el flujo Menú → Subject Overview funciona end-to-end con mensajería ZMQ, la tractografía (incluyendo carga de bundles desde la BD, filtrado por checkpoints con VTK 9 y transformaciones DARTEL) fue validada en runtime, y la aplicación fue correctamente apuntada al dataset de producción **KMC400** (312 sujetos, `H:\kmc400`) en lugar del dataset piloto KMC40.

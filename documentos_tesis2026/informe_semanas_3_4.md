# Informe Técnico — Semanas 3 y 4
## Modernización de BravizReloaded: Migración Python 2 → Python 3

**Proyecto:** BravizReloaded — Plataforma de análisis visual interactivo de datos cerebrales  
**Período:** Semana 3 (2 mar 2026) — Semana 4 (9 mar 2026)  
**Desarrolladores:** Juanita (capa de datos) + Felipe (arquitectura modular)  
**Entorno:** Python 3.9, PyQt5 5.15, VTK 9.5.2, nibabel 5.3.3, NumPy 2.0.2, pandas 2.3.2

---

## Contexto del Proyecto

BravizReloaded es un framework de escritorio para análisis visual interactivo de datos de neuroimagen (MRI, fMRI, DTI). El proyecto original fue desarrollado en Python 2.7 con PyQt4 por Diego Angulo. El objetivo de la tesis es migrarlo completamente a Python 3.12 + PyQt5, modernizando su arquitectura en el proceso.

El alcance definido en el plan de desarrollo se limita al módulo **Subject Overview** — la aplicación principal que permite explorar datos de un sujeto a la vez — más la infraestructura mínima necesaria para que funcione.

---

## Semana 3

### Objetivo

Dos frentes paralelos:
- **Juanita:** Validar y estabilizar la capa de datos (`readAndFilter/`)
- **Felipe:** Diseñar e implementar la arquitectura modular de Subject Overview

---

### Track Juanita — Correcciones en la capa de datos

#### 1. `braviz/readAndFilter/readDartelTransform.py`

**Problema:** Uso de `xrange()`, función de Python 2 eliminada en Python 3.

**Línea original:**
```python
indexes = list(map(xrange, dimensions))
```

**Corrección:**
```python
indexes = list(map(range, dimensions))
```

**Por qué:** En Python 3, `xrange` no existe. Su equivalente es `range`, que en Python 3 ya es lazy (no crea la lista en memoria de golpe), por lo que el comportamiento es equivalente.

---

#### 2. `braviz/utilities.py`

**Problema 1:** Uso de `.iteritems()`, método de diccionarios de Python 2 eliminado en Python 3.

**Original:**
```python
for k, sub_d in rec_dict.iteritems():
```

**Corrección:**
```python
for k, sub_d in rec_dict.items():
```

**Problema 2:** La función `set_pyqt_api_2()` llamaba a `sip.setapi()`, API que no existe en PyQt5. En PyQt4 se usaba para seleccionar el modo de compatibilidad de strings; en PyQt5 esto ya no es necesario porque solo existe una API.

**Original:**
```python
def set_pyqt_api_2():
    import sip
    sip.setapi('QString', 2)
    sip.setapi('QVariant', 2)
    # ... más llamadas
```

**Corrección:**
```python
def set_pyqt_api_2():
    pass  # no-op en PyQt5: sip.setapi() no existe ni es necesario
```

**Problema 3:** `uuid.uuid1().get_hex()` es un método de Python 2. En Python 3, el atributo es `.hex`.

**Original:**
```python
def get_instance_id():
    ui = uuid.uuid1()
    return ui.get_hex()
```

**Corrección:**
```python
def get_instance_id():
    ui = uuid.uuid1()
    return ui.hex
```

---

#### 3. `braviz/readAndFilter/kmc_abstract.py`, `kmc40.py`, `kmc400.py`, `filter_fibers.py`

**Problema:** API deprecada de nibabel. En nibabel 3.x, los métodos `get_data()`, `get_affine()` y `get_shape()` fueron marcados como deprecados. En nibabel 5.x (versión instalada), lanzan `ExpiredDeprecationError` al ser llamados — es decir, crashean el programa.

**Correcciones aplicadas en los 4 archivos:**

| Código antiguo (nibabel < 3) | Código moderno (nibabel 4+) |
|---|---|
| `img.get_data()` | `img.get_fdata()` |
| `img.get_affine()` | `img.affine` |
| `img.get_shape()` | `img.shape` |

**Ejemplo concreto en `kmc_abstract.py`:**
```python
# ANTES
affine = tracks_img.get_affine()
img_data = tracks_img.get_data()
m = aparc_img.get_affine()
Tf = T1_func_img.get_affine()

# DESPUÉS
affine = tracks_img.affine
img_data = tracks_img.get_fdata()
m = aparc_img.affine
Tf = T1_func_img.affine
```

**En `kmc40.py` también:**
```python
# ANTES
log.error(e.message)  # atributo de Python 2

# DESPUÉS
log.error(str(e))     # Python 3: las excepciones no tienen .message
```

---

#### 4. `braviz/interaction/connection.py`

**Problema:** `pd.Int64Index` fue eliminado en pandas 2.0. También `.to_native_types()` fue eliminado.

**Original:**
```python
elif isinstance(o, pd.Int64Index):
    return o.to_native_types()
```

**Corrección:**
```python
elif isinstance(o, pd.Index) and o.dtype == np.int64:
    return o.astype(str).tolist()
```

**Por qué:** En pandas 2.0, los índices especializados (`Int64Index`, `Float64Index`, etc.) fueron unificados en un único `pd.Index` con dtype. La verificación ahora se hace comprobando el dtype del índice genérico.

---

#### 5. `requirements.txt` (archivo nuevo)

Se creó el archivo `requirements.txt` en la raíz del proyecto con las versiones exactas del entorno de desarrollo verificado:

```
vtk>=9.3
PyQt5>=5.15
PyQtWebEngine>=5.15
nibabel>=5.0
numpy>=2.0
scipy>=1.13
pandas>=2.0
matplotlib>=3.9
seaborn>=0.13
pyzmq>=27.0
psutil>=7.0
tornado>=6.0
pyreadstat
```

---

#### 6. `tests/test_data_layer.py` (archivo nuevo)

Se creó una suite de tests de integración para verificar que la capa de datos funciona correctamente en Python 3. El archivo tiene 31 tests organizados en 7 clases:

| Clase de test | Qué verifica |
|---|---|
| `TestImports` | Que los 7 módulos principales de `readAndFilter/` importan sin error |
| `TestCacheModule` | `CacheContainer`, `cache_function`, `memo_ten` — sistema de caché LRU |
| `TestUtilities` | `set_pyqt_api_2()`, `get_instance_id()`, `get_leafs()`, `remove_non_ascii()` |
| `TestNibabelAPI` | Carga de NIfTI con API moderna: `.affine`, `.shape`, `get_fdata()` |
| `TestTabularData` | Conexión SQLite + `pandas.read_sql()` con BD temporal en memoria |
| `TestNumPy2Compatibility` | Tipos `np.bool_`, `np.int64`, `np.float64`, `.tobytes()` |
| `TestAutoReaderImport` | Que `BravizAutoReader` importa sin error |

**Resultado:** 31/31 tests pasan.

---

### Track Felipe — Arquitectura modular de Subject Overview

#### Contexto: el problema del monolito

El archivo original `braviz/applications/subject_overview.py` tenía ~1,400 líneas de código en una sola clase `SubjectOverviewApp` que mezclaba tres responsabilidades completamente distintas:

1. **Acceso a datos:** llamadas directas a `BravizAutoReader`, `tabular_data`, `user_data`
2. **Lógica de negocio:** cambio de sujeto, navegación, freeze, escenarios, ZMQ
3. **Interfaz gráfica:** construcción de widgets, señales Qt, renderizado VTK

Esta mezcla hace el código imposible de testear, difícil de mantener y muy frágil ante cambios.

#### Solución: patrón MVC (Model-View-Controller) adaptado

Se creó el paquete `braviz/applications/subject_overview/` con 5 archivos nuevos que reemplazan al monolito con una arquitectura de 3 capas:

```
braviz/applications/subject_overview/
├── __init__.py        ← exports del paquete
├── data_service.py    ← capa de datos (Juanita S4)
├── controller.py      ← lógica de negocio
├── view.py            ← interfaz gráfica pura
└── app.py             ← punto de entrada + wiring
```

El monolito original `subject_overview.py` se conservó sin modificar como referencia.

---

#### Archivo 1: `braviz/applications/subject_overview/__init__.py`

Expone los 4 componentes del paquete hacia el exterior:

```python
from .data_service import SubjectDataService
from .controller import SubjectOverviewController
from .view import SubjectOverviewView
from .app import create_app, run

__all__ = [
    "SubjectDataService",
    "SubjectOverviewController",
    "SubjectOverviewView",
    "create_app",
    "run",
]
```

Permite importar así desde cualquier lugar del proyecto:
```python
from braviz.applications.subject_overview import SubjectDataService
```

---

#### Archivo 2: `braviz/applications/subject_overview/data_service.py`

**Responsabilidad única:** Ser el único punto de acceso a los datos. Ni la View ni el Controller tocan `BravizAutoReader` directamente.

**Clase principal:** `SubjectDataService`

**Constructor:**
```python
def __init__(self, config_file_path=None):
    self._config = get_config(config_file_path)
    self._reader = braviz.readAndFilter.BravizAutoReader()
```

**26 métodos públicos** organizados en 7 grupos:

| Grupo | Métodos | Qué hace |
|---|---|---|
| Reader | `get_reader()` | Expone el reader solo cuando es estrictamente necesario |
| Configuración | `get_default_subject()`, `get_default_variables()` | Lee la config del archivo `.cfg` |
| Sujetos | `get_subjects()`, `get_subject_variables()` | Lista de sujetos y sus variables clínicas |
| Modalidades | `get_available_images()`, `get_available_labels()`, `get_available_fmri_paradigms()`, `get_tracula_index()`, `get_available_modalities_dict()` | Qué tipos de datos hay en el proyecto |
| Carga de datos | `get_image()`, `get_model()`, `get_fibers()`, `get_tracula()`, `get_surface()`, `get_fmri_contour_image()` | Carga datos reales del sujeto |
| Variables | `get_all_variables()`, `get_var_name()`, `get_var_idx()` | Acceso al catálogo de variables clínicas |
| Escenarios/Comentarios | `get_comment()`, `save_comment()`, `load_scenario_data()`, `save_scenario()` | Persistencia de anotaciones y estados |

**Principio de manejo de errores:** Todos los métodos que acceden a datos reales tienen `try/except`. Si el dato no existe (sujeto sin MRI, archivo faltante, etc.), el método devuelve `None`, `[]` o `{}` en lugar de lanzar una excepción. Esto evita que la UI crashee cuando falta un dato.

**Ejemplo:**
```python
def get_image(self, subject_id, image_class, image_name, space="subject", contrast=None):
    try:
        kwargs = {"name": image_name, "space": space}
        if contrast is not None:
            kwargs["contrast"] = contrast
        return self._reader.get(image_class, subject_id, **kwargs)
    except Exception as e:
        self._log.warning(
            "No se pudo cargar imagen %s/%s para sujeto %s: %s",
            image_class, image_name, subject_id, e
        )
        return None
```

---

#### Archivo 3: `braviz/applications/subject_overview/controller.py`

**Responsabilidad única:** Lógica de negocio. No tiene widgets Qt. No accede a datos directamente. Coordina Service y View.

**Clase principal:** `SubjectOverviewController`

**Constructor — inyección de dependencias:**
```python
def __init__(self, data_service, view, uid, messages_client=None):
    self._service = data_service   # acceso a datos
    self._view = view              # referencia a la UI
    self._uid = uid                # ID único para ZMQ
    self._messages_client = messages_client
```

**Estado interno que maneja:**
- `_current_subject`: ID del sujeto actualmente mostrado
- `_previous_subject`: Para la función "volver al anterior"
- `_frozen`: Si el sujeto está congelado (no cambia con mensajes ZMQ)
- `_loading_scenario`: Flag para no loguear durante carga de escenario
- `_current_sample`: Lista de sujetos de la muestra activa

**Métodos principales:**

| Método | Descripción |
|---|---|
| `initialize(initial_subject, initial_scenario)` | Arranca el estado inicial tras que la UI esté lista |
| `change_subject(new_subject, broadcast)` | Cambia el sujeto: actualiza estado, notifica ZMQ, ordena a View que se actualice |
| `go_to_next_subject()` | Avanza al siguiente en la muestra circulando |
| `go_to_previous_subject()` | Retrocede al anterior en la muestra |
| `reload_last_subject()` | Vuelve al sujeto previo |
| `toggle_freeze(frozen)` | Activa/desactiva congelamiento del sujeto |
| `update_sample(new_sample)` | Actualiza la muestra activa |
| `receive_message(msg)` | Procesa mensajes ZMQ entrantes |
| `get_state_dict()` | Serializa estado completo para guardar escenario |
| `load_scenario(state)` | Restaura un escenario guardado |
| `save_current_comment()` | Pide el texto a la View y lo guarda via Service |

**Flujo de `change_subject()`:**
```
1. Verificar que no está frozen
2. Si es un cambio real → broadcast ZMQ a otras apps
3. Actualizar _previous_subject y _current_subject
4. Pedir comentario al Service → enviar a View
5. Pedir al VTK viewer (via View) que cambie de sujeto
6. Mostrar status en barra inferior
7. Loguear la acción
```

**Manejo de escenarios:** Un escenario es una "foto" completa del estado de la aplicación serializada como diccionario Python. Se guarda en SQLite via el Service. El Controller recolecta el estado de cada panel llamando a métodos `get_*_state()` de la View, los une en un dict y los pasa al Service para persistir.

---

#### Archivo 4: `braviz/applications/subject_overview/view.py`

**Responsabilidad única:** Interfaz gráfica pura. Hereda de `QMainWindow`. No accede a datos. Se comunica con el Controller exclusivamente mediante señales Qt.

**Clase principal:** `SubjectOverviewView(QMainWindow)`

**Señales Qt emitidas (acciones del usuario → Controller):**

```python
subject_next_requested   = pyqtSignal()       # click en "→"
subject_prev_requested   = pyqtSignal()       # click en "←"
subject_reload_requested = pyqtSignal()       # click en "reload"
subject_id_entered       = pyqtSignal(str)    # escribir ID en caja de texto
subject_selected_from_table = pyqtSignal(str) # click en tabla de sujetos
subject_freeze_toggled   = pyqtSignal(bool)   # toggle del checkbox freeze
comment_save_requested   = pyqtSignal()       # click en "guardar comentario"
save_scenario_requested  = pyqtSignal()       # menú → guardar escenario
load_scenario_requested  = pyqtSignal()       # menú → cargar escenario
screenshot_requested     = pyqtSignal()       # menú → tomar screenshot
```

**Método `connect_controller(controller)`:**  
Conecta todas las señales de la View a los métodos del Controller. Se llama desde `app.py` después de crear ambos objetos:

```python
def connect_controller(self, controller):
    self._controller = controller
    self.subject_next_requested.connect(controller.go_to_next_subject)
    self.subject_prev_requested.connect(controller.go_to_previous_subject)
    self.subject_reload_requested.connect(controller.reload_last_subject)
    self.subject_id_entered.connect(controller.change_subject)
    self.subject_freeze_toggled.connect(controller.toggle_freeze)
    self.comment_save_requested.connect(controller.save_current_comment)
    self.save_scenario_requested.connect(controller.save_scenario_dialog)
    self.load_scenario_requested.connect(controller.load_scenario_dialog)
```

**Construcción de la UI (`_setup_gui`):**  
Instancia el archivo generado `Ui_subject_overview` y conecta todos los widgets internos. Los widgets son los mismos que en el monolito original; lo que cambia es quién maneja los eventos: la View solo emite señales, el Controller decide qué hacer.

**Componentes visuales principales:**
- `QSubjectViewerWidget` — widget VTK para renderizado 3D
- `SubjectsTable` — modelo Qt para la tabla de sujetos con variables clínicas
- `SubjectDetails` — modelo Qt para los detalles del sujeto seleccionado
- `StructureTreeModel` — árbol de estructuras cerebrales (segmentaciones FreeSurfer)
- `BundlesSelectionList` — lista de bundles de tractografía
- `SimpleCheckModel` — lista de bundles TRACULA con checkboxes
- `SampleManager` — gestión de la muestra de sujetos
- `ContextVariablesPanel` — panel lateral de variables de contexto
- `ImageComboBoxManager` / `ContrastComboManager` — gestión de combos de modalidad/contraste

**Métodos de actualización (Controller → View):**

| Método | Qué actualiza en pantalla |
|---|---|
| `update_subject_display(subject_id, comment)` | Labels de ID, campo de comentario, highlight en tabla |
| `update_sample_display(sample)` | Validador del campo de texto, tabla de sujetos |
| `set_subject_navigation_enabled(enabled)` | Habilita/deshabilita botones de navegación |
| `show_error(message)` | Muestra mensaje en barra de estado |
| `show_status(message, ms)` | Muestra mensaje temporal en barra de estado |
| `get_vtk_viewer()` | Devuelve el `SubjectViewer` interno para que el Controller lo use |

**Métodos `get_*_state()` / `apply_*_state()`:**  
Para cada panel de la interfaz existe un par de métodos que serializan/deserializan su estado para los escenarios. Por ejemplo:

```python
def get_image_state(self):
    # Lee el estado actual del panel de imagen
    return {
        "image_class": ...,
        "image_name": ...,
        "orientation": ...,
        ...
    }

def apply_image_state(self, state):
    # Restaura el panel de imagen al estado guardado
    ...
```

---

#### Archivo 5: `braviz/applications/subject_overview/app.py`

**Responsabilidad única:** Instanciar y conectar los 3 componentes. Es el único lugar donde `SubjectDataService`, `SubjectOverviewView` y `SubjectOverviewController` se conocen entre sí.

**Función `create_app()`:**
```python
def create_app(server_broadcast=None, server_receive=None,
               scenario=None, subject=None):

    # 1. Crear el servicio de datos
    service = SubjectDataService()

    # 2. Crear el cliente ZMQ (opcional)
    messages_client = None
    if server_broadcast or server_receive:
        messages_client = MessageClient(server_broadcast, server_receive)

    # 3. Crear la Vista (recibe service para inicializar modelos Qt)
    view = SubjectOverviewView(data_service=service,
                               messages_client=messages_client)

    # 4. Crear el Controlador
    controller = SubjectOverviewController(data_service=service,
                                           view=view,
                                           uid=get_instance_id(),
                                           messages_client=messages_client)

    # 5. Conectar mensajes ZMQ → Controller
    if messages_client:
        messages_client.message_received.connect(controller.receive_message)

    # 6. Conectar señales View → Controller
    view.connect_controller(controller)

    # 7. Diferir la inicialización al event loop (para que VTK esté listo)
    QtCore.QTimer.singleShot(0, lambda: controller.initialize(
        initial_subject=subject,
        initial_scenario=scenario
    ))

    return view
```

**Por qué `QTimer.singleShot(0, ...)`:** El widget VTK (`QVTKRenderWindowInteractor`) necesita que la ventana Qt esté completamente construida y visible antes de poder recibir datos de imagen. Diferir la inicialización al primer tick del event loop garantiza que VTK esté listo.

**Función `run()`:** Crea el `QApplication`, llama a `create_app()`, muestra la ventana, llama a `view.start()` (inicializa VTK) y entra al event loop.

**Punto de entrada desde línea de comandos:**
```python
if __name__ == "__main__":
    configure_logger_from_conf("subject_overview")
    run(server_broadcast, server_receive, scenario, subject)
```

---

## Semana 4

### Objetivo

- **Juanita:** Completar `SubjectDataService` con carga real de todos los tipos de datos
- **Felipe:** Completar `SubjectOverviewView` y `Controller` con señales reales y navegación funcional

Además, se identificó y corrigió un prerequisito de Semana 2 que había quedado pendiente.

---

### Prerequisito pendiente: `braviz/interaction/logic_bundle_model.py`

Al intentar importar el módulo completo, se descubrió que este archivo aún tenía PyQt4. Este archivo no estaba en la lista explícita de Semana 2 pero es una dependencia transitiva de `qt_dialogs.py` → `view.py`.

**Cadena de dependencias:**
```
view.py
  └── qt_dialogs.py
        └── logic_bundle_model.py  ← tenía PyQt4
```

**Corrección:**
```python
# ANTES
import PyQt4.QtCore as QtCore
from PyQt4.QtCore import QAbstractItemModel

# DESPUÉS
import PyQt5.QtCore as QtCore
from PyQt5.QtCore import QAbstractItemModel
```

Solo se cambiaron estas 2 líneas. El resto del archivo es Python puro (la clase `LogicBundleNode` y el modelo `LogicBundleQtTree`) y no requirió cambios.

---

### Completar `SubjectDataService` — carga de datos reales

Se agregaron 12 métodos nuevos al `data_service.py` para cubrir todos los tipos de datos que la View necesita del sujeto:

#### Grupo: Carga de datos del sujeto

**`get_image(subject_id, image_class, image_name, space, contrast)`**  
Carga un volumen de imagen (MRI, FA, MD, fMRI, LABEL) via `reader.get()`. Devuelve `vtkImageData` o `None`.

**`get_model(subject_id, structure_name, space)`**  
Carga una segmentación 3D de FreeSurfer (ej: `'Left-Hippocampus'`). Devuelve `vtkPolyData` o `None`.

**`get_fibers(subject_id, space)`**  
Carga la tractografía completa del sujeto. Devuelve `vtkPolyData` o `None`.

**`get_tracula(subject_id, bundle_name, space)`**  
Carga un bundle TRACULA específico. Devuelve `vtkPolyData` o `None`.

**`get_surface(subject_id, hemi, surface_name, scalar, space)`**  
Carga una superficie FreeSurfer (pial, white) con escalares opcionales (curvaturas, grosor cortical). Devuelve `vtkPolyData` o `None`.

**`get_fmri_contour_image(subject_id, paradigm, contrast, space)`**  
Carga el mapa de activación fMRI para mostrar como contornos superpuestos. Devuelve `vtkImageData` o `None`.

#### Grupo: Estructuras disponibles

**`get_available_structures()`**  
Devuelve el árbol jerárquico de estructuras cerebrales segmentadas disponibles en el dataset.

**`get_scalar_metrics(subject_id, structure_name)`**  
Devuelve métricas escalares (volumen, área, etc.) de una estructura para un sujeto.

#### Grupo: Variables clínicas

**`get_all_variables()`**  
Devuelve el catálogo completo de variables clínicas disponibles en la BD SQLite.

**`get_var_name(var_idx)`**  
Convierte un índice numérico de variable a su nombre.

**`get_var_idx(var_name)`**  
Convierte el nombre de una variable a su índice numérico.

---

### Correcciones adicionales descubiertas al ejecutar la app

Al intentar correr la app con datos reales, surgieron varios bugs de migración que no eran visibles hasta tener el dataset conectado:

#### `braviz/interaction/qt_models.py` — pandas `.get_values()` eliminado

**Problema:** El método `.get_values()` de los índices pandas fue eliminado en pandas 2.0.

**Ocurrencias corregidas (3):**
```python
# ANTES
return regs_col.get_values()          # líneas 481, 489
vars_df.index.get_values()            # línea 1319

# DESPUÉS
return regs_col.to_numpy()
vars_df.index.to_numpy()
```

#### `braviz/readAndFilter/link_with_rdf.py` — archivo CSV abierto en modo bytes

**Problema:** Archivo CSV abierto con `"rb"` (modo bytes), pero `csv.reader` en Python 3 espera strings, no bytes.

**Original:**
```python
with open(path, "rb") as f:
    r = csv.reader(f)
    pretty_names = dict(t for t in r)
```

**Corrección:**
```python
with open(path, "r", encoding="utf-8", newline="") as f:
    r = csv.reader(f)
    pretty_names = dict(t for t in r)
```

#### `braviz/interaction/qt_guis/subject_overview.py` — `QObject.connect()` eliminado en PyQt5

**Problema:** La sintaxis antigua `QtCore.QObject.connect(widget, QtCore.SIGNAL("signal"), slot)` fue eliminada en PyQt5.

**Original:**
```python
QtCore.QObject.connect(self.slice_spin, QtCore.SIGNAL("valueChanged(int)"), self.slice_slider.setValue)
QtCore.QObject.connect(self.slice_slider, QtCore.SIGNAL("valueChanged(int)"), self.slice_spin.setValue)
```

**Corrección (sintaxis PyQt5):**
```python
self.slice_spin.valueChanged.connect(self.slice_slider.setValue)
self.slice_slider.valueChanged.connect(self.slice_spin.setValue)
```

#### `braviz/readAndFilter/images.py` — `get_data()` de nibabel

**Problema:** El archivo `images.py` tenía dos llamadas a `get_data()` de nibabel que habían sido corregidas en `kmc_abstract.py` pero no aquí.

**Corrección 1:**
```python
# ANTES
data = nifti_rgb.get_data()

# DESPUÉS
data = nifti_rgb.get_fdata(dtype=nifti_rgb.header.get_data_dtype())
```

**Corrección 2:**
```python
# ANTES
d = nii.get_data()
return numpy2vtk_img(d)

# DESPUÉS
d = np.asanyarray(nii.dataobj)
return numpy2vtk_img(d)
```

**Nota sobre `np.asanyarray(nii.dataobj)`:** Esta es la forma recomendada para obtener los datos de un NIfTI preservando el dtype original sin la conversión a float64 que hace `get_fdata()`. Es equivalente al comportamiento original de `get_data()`.

---

### `setup.py` — actualización completa

El `setup.py` original era de Python 2 y listaba dependencias inexistentes. Se reescribió completamente:

**Cambios:**
- Versión: `3.0` → `4.0.0`
- `packages=['braviz', 'braint']` → `find_packages()` (detecta automáticamente todos los subpaquetes)
- `python_requires=">=3.9"` (antes no existía esta restricción)
- Dependencias actualizadas: eliminado `PyQt4`, `savReaderWriter`, `futures`, `xlrd`, `XlsxWriter`, `rpy2`
- Agregado `PyQt5>=5.15`, `PyQtWebEngine>=5.15`, `openpyxl>=3.1`
- `pyreadstat` movido a `extras_require["spss"]` (requiere compilador C++)
- **Entry point nuevo:** `braviz-subject-overview` → ejecuta `braviz.applications.subject_overview.app:run`
- Classifiers actualizados a Python 3.9 / 3.12

El entry point permite lanzar la aplicación con un comando corto desde cualquier carpeta:
```bash
braviz-subject-overview
```

Equivalente a:
```bash
python -m braviz.applications.subject_overview.app
```

### `braviz/applications/kmc40_hosts.cfg` — configuración del entorno local

Se agregó la entrada para la máquina de desarrollo:
```ini
[Usuario]
data root = H:\KAB-db
memory (mb) = 4000
```

El archivo `kmc40_hosts.cfg` mapea hostnames de máquinas a rutas de datos. Esto permite que el mismo código funcione en distintas máquinas sin modificar el código fuente.

---

## Resumen de archivos modificados / creados

### Archivos modificados (correcciones de migración)

| Archivo | Problema corregido |
|---|---|
| `braviz/readAndFilter/readDartelTransform.py` | `xrange` → `range` |
| `braviz/utilities.py` | `iteritems()`, `set_pyqt_api_2()`, `uuid.get_hex()` |
| `braviz/readAndFilter/kmc_abstract.py` | nibabel: `get_data()`, `get_affine()` |
| `braviz/readAndFilter/kmc40.py` | nibabel: `get_data()`, `get_affine()`; `e.message` |
| `braviz/readAndFilter/kmc400.py` | nibabel: `get_data()`, `get_affine()` |
| `braviz/readAndFilter/filter_fibers.py` | nibabel: `get_data()`, `get_affine()` |
| `braviz/readAndFilter/images.py` | nibabel: `get_data()` → `get_fdata()` / `np.asanyarray()` |
| `braviz/readAndFilter/link_with_rdf.py` | CSV: `"rb"` → `"r", encoding="utf-8"` |
| `braviz/interaction/connection.py` | pandas: `pd.Int64Index`, `.to_native_types()` |
| `braviz/interaction/qt_models.py` | pandas: `.get_values()` → `.to_numpy()` |
| `braviz/interaction/logic_bundle_model.py` | PyQt4 → PyQt5 |
| `braviz/interaction/qt_guis/subject_overview.py` | `QObject.connect()` → sintaxis PyQt5 |
| `braviz/applications/kmc40_hosts.cfg` | Agregada entrada para máquina local |
| `setup.py` | Reescrito completo para Python 3 |

### Archivos creados (nuevos)

| Archivo | Descripción |
|---|---|
| `requirements.txt` | Dependencias con versiones exactas del entorno verificado |
| `tests/test_data_layer.py` | 31 tests de integración para la capa de datos |
| `braviz/applications/subject_overview/__init__.py` | Paquete con exports |
| `braviz/applications/subject_overview/data_service.py` | Capa de acceso a datos (26 métodos) |
| `braviz/applications/subject_overview/controller.py` | Lógica de negocio (15 métodos) |
| `braviz/applications/subject_overview/view.py` | Interfaz gráfica pura (~1,016 líneas) |
| `braviz/applications/subject_overview/app.py` | Wiring + punto de entrada |

---

## Diagrama de flujo de la nueva arquitectura

```
┌─────────────────────────────────────────────────────────────────┐
│                         app.py                                  │
│   1. Crea SubjectDataService                                    │
│   2. Crea SubjectOverviewView(service)                          │
│   3. Crea SubjectOverviewController(service, view, uid)         │
│   4. view.connect_controller(controller)                        │
│   5. QTimer → controller.initialize()                          │
└───────────────────┬─────────────────────────────────────────────┘
                    │
        ┌───────────▼───────────┐
        │  SubjectDataService   │  ← Python puro, sin Qt, sin VTK
        │  (data_service.py)    │     Encapsula BravizAutoReader
        │                       │     Manejo de errores incluido
        └───────────┬───────────┘
                    │ llama métodos
        ┌───────────▼───────────┐          ┌──────────────────┐
        │SubjectOverviewController│◄────────│  ZMQ MessageBus  │
        │   (controller.py)       │         │  (inter-proceso) │
        │                         │────────►│                  │
        └───────────┬─────────────┘         └──────────────────┘
                    │ llama update_*()
                    │ recibe get_*_state()
        ┌───────────▼───────────┐
        │  SubjectOverviewView  │  ← QMainWindow
        │     (view.py)         │     Emite señales Qt
        │                       │     No accede a datos
        │  ┌─────────────────┐  │
        │  │ QSubjectViewer  │  │  ← VTK rendering
        │  │    (VTK)        │  │
        │  └─────────────────┘  │
        └───────────────────────┘
```

---

## Cómo ejecutar el proyecto

**Requisito:** Disco con datos KMC40 conectado en `H:\KAB-db`

```powershell
# Desde la carpeta del proyecto
cd "c:\Users\felip\OneDrive\Escritorio\TESIS2026\BravizReloaded"

# Opción 1: módulo Python
python -m braviz.applications.subject_overview.app

# Opción 2: entry point (desde cualquier carpeta)
braviz-subject-overview

# Correr tests
python -m pytest tests/test_data_layer.py -v
```

---

## Resultado verificado

Al correr la aplicación con el disco de datos conectado:

- La ventana de Subject Overview se abre correctamente
- La tabla de sujetos carga los datos clínicos desde SQLite
- El árbol de estructuras cerebrales se construye desde FreeSurfer
- El Controller inicializa el sujeto 144 (default configurado)
- Los logs muestran `Subject Overview iniciando event loop` sin errores fatales
- Los tests de integración: **31/31 PASSED**

# BravizReloaded

**Brain Data Interactive Visualization — Versión modernizada (Python 3 + PyQt5)**

Este documento cubre el estado actual del sistema, la arquitectura, las instrucciones de instalación y ejecución, y el historial de cambios realizados durante el proyecto de grado 2026-01.

---

## Tabla de contenidos

1. [¿Qué es Braviz?](#1-qué-es-braviz)
2. [Estado actual del proyecto](#2-estado-actual-del-proyecto)
3. [Arquitectura del sistema](#3-arquitectura-del-sistema)
4. [Requisitos del entorno](#4-requisitos-del-entorno)
5. [Instalación paso a paso](#5-instalación-paso-a-paso)
6. [Configuración de datos (datasets KMC)](#6-configuración-de-datos-datasets-kmc)
7. [Cómo ejecutar cada módulo](#7-cómo-ejecutar-cada-módulo)
8. [Módulo Subject Overview — nueva arquitectura MVC](#8-módulo-subject-overview--nueva-arquitectura-mvc)
9. [Historial de migración por módulo](#9-historial-de-migración-por-módulo)
10. [Bugs conocidos y trabajo pendiente](#10-bugs-conocidos-y-trabajo-pendiente)
11. [Comandos útiles de diagnóstico](#11-comandos-útiles-de-diagnóstico)

---

## 1. ¿Qué es Braviz?

Braviz es una plataforma de escritorio para **análisis visual interactivo de datos cerebrales**. Permite a investigadores explorar neuroimágenes (MRI, fMRI, DTI/tractografía), realizar análisis estadísticos integrados (ANOVA, regresión lineal, Random Forest) y gestionar cohortes de múltiples sujetos.

**Autor original:** Diego Angulo — desarrollo en Python 2.7 + PyQt4.

**Proyecto de grado 2026-01 (Juanita Gil y Felipe Carvajal):** Migración completa a Python 3 + PyQt5 + bibliotecas modernas. Módulos renovados: *Subject Overview* (refactorizado con arquitectura modular MVC), *ANOVA* (rpy2 3.5+, R 4.5, pandas 2/3, PyQt5), *Linear Model* (eliminada dependencia de `arm`, estandarización en Python, 6 fases de corrección) y *Menú principal* (PyQt5, ZMQ Python 3).

### Aplicaciones que componen el sistema

| Módulo | Archivo de entrada | Descripción |
|---|---|---|
| **Menú principal** | `braviz/applications/braviz_menu3.py` | Orquestador; lanza las demás apps y maneja el bus ZMQ |
| **Subject Overview** | `braviz/applications/subject_overview/` (paquete) | Explorador 3D por sujeto (MRI, superficies, tractografía) |
| **ANOVA** | `braviz/applications/anova_task.py` | Análisis de varianza sobre variables clínicas |
| **Linear Model** | `braviz/applications/lm_task.py` | Regresión lineal normalizada con R |
| **Correlaciones** | `braviz/applications/correlations.py` | Matrices de correlación |
| **fMRI Explorer** | `braviz/applications/fmri_explorer.py` | *(pendiente de migrar)* |
| **ROI Builder** | `braviz/applications/build_roi.py` | *(pendiente de migrar)* |

### Flujo de comunicación entre aplicaciones

Cada ventana es un proceso independiente. Se comunican por **ZMQ** a través de un broker en el menú principal:

```
App 1 ──PUSH──▶ MessageServer ──PUB──▶ App 1
App 2 ──PUSH──▶ (braviz_menu3)──PUB──▶ App 2
App N ──PUSH──▶               ──PUB──▶ App N
```

---

## 2. Estado actual del proyecto

### ✅ Módulos migrados y funcionales

| Módulo | Estado | Notas |
|---|---|---|
| `readAndFilter/` (capa de datos) | ✅ Completo | nibabel 5, NumPy 2, pandas 3, VTK 9 |
| `interaction/` (widgets, modelos, R) | ✅ Completo | rpy2 3.5+, PyQt5, pandas 3 |
| `visualization/` (VTK, matplotlib) | ✅ Completo | VTK 9.6, matplotlib 3.10, seaborn 0.13 |
| **Subject Overview** (app principal) | ✅ Completo | Nueva arquitectura MVC; flujo ZMQ end-to-end |
| **ANOVA** | ✅ Completo | R 4.5 + paquete `car`; BD migra automáticamente |
| **Linear Model** | ✅ Completo | 6 fases de corrección; eliminada dependencia de `arm` |
| **Menú principal** (`braviz_menu3`) | ✅ Completo | PyQt5; ZMQ bytes/strings corregido |
| `interaction/connection.py` | ✅ Completo | ZMQ bytes vs strings (8 fixes) |
| `qt_guis/` usados por alcance | ✅ Completo | 12 archivos migrados de señales PyQt4 |

### ⏳ Módulos pendientes (fuera del alcance 2026)

| Módulo | Estado | Problema conocido |
|---|---|---|
| `fmri_explorer.py` | ⏳ Pendiente | Múltiples patrones PyQt4; `df.loc[sample]` sin intersection |
| `build_roi.py` | ⏳ Pendiente | Patrones PyQt4; sin auditar |
| `measure_task.py` | ⏳ Pendiente | Sin auditar |
| `logic_bundles.py` | ⏳ Pendiente | Sin auditar |
| Exportadores (Excel, SPSS) | ⏳ Pendiente | `savReaderWriter` reemplazar por `pyreadstat` |
| `tornado_connection.py` | ⏳ Deuda | `@gen.coroutine` funcional pero legacy; migrar a `async/await` |
| `qt_guis/` para módulos pendientes | ⏳ Pendiente | Aún tienen `QObject.connect(SIGNAL(...))` de PyQt4 |

---

## 3. Arquitectura del sistema

### Capas del sistema

```
┌─────────────────────────────────────────────────────────────────┐
│                     APLICACIONES (applications/)                │
│  Menú principal · Subject Overview · ANOVA · Linear Model      │
│  Correlaciones · fMRI Explorer* · Build ROI* · Measure Task*   │
├──────────────────────────┬──────────────────────────────────────┤
│   INTERACCIÓN            │   VISUALIZACIÓN                      │
│   (interaction/)         │   (visualization/)                   │
│                          │                                      │
│  Widgets Qt personalizados│  VTK 3D (volúmenes, superficies,   │
│  Modelos Qt (MVC)        │  fibras)                             │
│  Diálogos y GUIs         │  matplotlib 2D (gráficos estadíst.) │
│  Mensajería ZMQ          │  D3.js (web interactivo)            │
│  Integración con R (rpy2)│  fMRI overlay                       │
├──────────────────────────┴──────────────────────────────────────┤
│                  DATOS (readAndFilter/)                         │
│  Lectores NIfTI (nibabel) · Caché LRU (psutil)                 │
│  SQLite (metadatos clínicos) · Transformaciones de coordenadas  │
│  Filtros de fibras DTI · FreeSurfer · SPM / DARTEL             │
└─────────────────────────────────────────────────────────────────┘
                              │
                    BUS DE MENSAJES (ZMQ)
                              │
                    SERVIDOR WEB (Tornado) puerto 8100
```

> `*` = pendiente de migrar

### Nueva arquitectura de Subject Overview (MVC)

El monolito original `subject_overview.py` (~1,400 líneas con todo mezclado) fue reemplazado por un paquete modular en `braviz/applications/subject_overview/`:

```
subject_overview/
├── __init__.py          ← exports del paquete
├── data_service.py      ← SubjectDataService: único punto de acceso a datos
├── controller.py        ← SubjectOverviewController: lógica de negocio
├── view.py              ← SubjectOverviewView(QMainWindow): UI pura
├── app.py               ← create_app() / run(): wiring y punto de entrada
└── __main__.py          ← permite python -m braviz.applications.subject_overview
```

**Flujo de comunicación:**

```
app.py
  1. Crea SubjectDataService (wrapper de BravizAutoReader)
  2. Crea SubjectOverviewView(service)
  3. Crea SubjectOverviewController(service, view, uid)
  4. view.connect_controller(controller)
  5. QTimer.singleShot(0) → controller.initialize()
```

- La **View** solo emite señales Qt. No toca datos directamente.
- El **Controller** recibe señales, coordina Service y View. No tiene widgets.
- El **Service** es el único que llama a `BravizAutoReader`. Maneja todos los errores devolviendo `None`/`[]` en vez de crashear.

El archivo `subject_overview.py` monolítico original se conserva en su lugar como referencia histórica.

---

## 4. Requisitos del entorno

### Python y bibliotecas

| Biblioteca | Versión mínima | Versión probada | Notas |
|---|---|---|---|
| Python | 3.11 | 3.11.9 | |
| PyQt5 | 5.15 | 5.15.11 | |
| PyQtWebEngine | 5.15 | 5.15.x | Para coordenadas paralelas D3.js |
| VTK | 9.3 | 9.6.1 | |
| nibabel | 5.0 | 5.4.2 | |
| NumPy | 2.0 | 2.4.4 | Breaking changes importantes en 2.0 |
| SciPy | 1.13 | 1.17.1 | |
| pandas | 2.0 | 3.0.3 | Breaking changes en 2.0, 2.2 y 3.0 |
| matplotlib | 3.9 | 3.10.9 | |
| seaborn | 0.13 | 0.13.2 | |
| pyzmq | 27.0 | 27.1.0 | |
| psutil | 7.0 | 7.2.2 | Para el sistema de caché LRU |
| tornado | 6.0 | 6.5.5 | Servidor web para D3.js |
| rpy2 | 3.5 | 3.6.7 | Solo necesario para ANOVA y Linear Model |

### R y paquetes R

| Componente | Versión probada | Notas |
|---|---|---|
| R | 4.6.0 | Instalar con Rtools 46 en Windows |
| `stats` | (base) | Se carga explícitamente (fix Windows) |
| `car` | cualquiera | Para ANOVA tipo III; instalar con `install.packages('car')` |

El paquete `arm` de R fue eliminado de las dependencias. Fue archivado de CRAN en octubre de 2022 y era necesario para normalizar coeficientes en Linear Model. La estandarización se realiza ahora en Python antes de llamar a R.

### Sistema operativo

Desarrollado y probado en **Windows 11**. La configuración del path de R DLLs en Windows se detalla en la sección 7.

---

## 5. Instalación paso a paso

### 1. Clonar el repositorio

```powershell
git clone <url-del-repo>
cd BravizReloaded
```

### 2. Crear entorno virtual

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Instalar dependencias Python

```powershell
pip install -r requirements.txt
```

O instalar el paquete en modo editable (recomendado):

```powershell
pip install -e .
```

### 4. Instalar R y el paquete `car`

1. Descargar e instalar [R 4.x](https://cran.r-project.org/) y Rtools desde CRAN.
2. Instalar el paquete `car` en la biblioteca de usuario (no requiere admin):

```powershell
& "C:\Program Files\R\R-4.6.0\bin\x64\R.exe" --no-save -e `
  "dir.create(Sys.getenv('R_LIBS_USER'), recursive=TRUE, showWarnings=FALSE);
   .libPaths(Sys.getenv('R_LIBS_USER'));
   install.packages('car', lib=Sys.getenv('R_LIBS_USER'),
                    repos='https://cloud.r-project.org')"
```

R instalará `car` y sus dependencias (`carData`, `pbkrtest`, `lme4`, etc.) en `%USERPROFILE%\AppData\Local\R\win-library\<version>`.

---

## 6. Configuración de datos (datasets KMC)

Braviz soporta dos datasets del estudio KMC:

| Dataset | Carpeta | Sujetos | Reader |
|---|---|---|---|
| **KMC40** | `H:\KAB-db` | ~50 (piloto) | `kmc40.py` → `Kmc40Reader` |
| **KMC400** | `H:\kmc400` | ~450 (312 con imágenes) | `kmc400.py` → `Kmc400Reader` |

El proyecto está configurado actualmente para **KMC400** (dataset de producción).

### Estructura de KMC400 en disco

```
kmc400/
├── freeSurfer_Tracula/   ← fuente de IDs de sujetos
├── nii/                  ← imágenes MRI, T2, FLAIR (una carpeta por sujeto)
├── tractography_w_cerebellum/  ← FA, MD, DTI, fibras (una carpeta por sujeto)
├── slicer_models/        ← APARC, WMPARC (segmentaciones)
├── dartel_template/      ← transformaciones DARTEL
├── tbss/                 ← TBSS statistics
└── spm/                  ← transformaciones SPM
```

### Archivos de configuración

#### `braviz/applications/braviz.cfg`

```ini
[Braviz]
project = kmc400          # ← cambiar a kmc40 si se usa el dataset piloto

[Default_Variables]
nominal1 = ubicac
numeric1 = WASI_FSIQ_4

[Defaults]
default_subject = 119
```

#### `braviz/applications/kmc400_hosts.cfg`

Mapea el nombre del equipo a las rutas de datos. Agregar una entrada por cada máquina nueva:

```ini
[NombreDeTuPC]
data root = H:\kmc400
dynamic data root = H:\kmc400-braviz
memory (mb) = 4000
```

- `data root`: datos estáticos (raw, solo lectura).
- `dynamic data root`: donde Braviz escribe datos generados (caché, bundles, escenarios SQLite).

El nombre del equipo se obtiene ejecutando `hostname` en la terminal.

#### Base de datos SQLite (dynamic data root)

La base de datos de usuario (`braviz-db.sqlite`) se crea automáticamente en el `dynamic data root` en el primer arranque. Contiene muestras de sujetos, bundles de tractografía guardados y escenarios. El esquema se migra automáticamente al iniciar si faltan columnas (por ejemplo, la columna `sample_size` añadida en 2026-01).

---

## 7. Cómo ejecutar cada módulo

### Configuración de entorno R (obligatoria antes de ANOVA o Linear Model)

En Windows, rpy2 requiere que los DLLs de R estén en el PATH del proceso. Las siguientes variables de entorno deben establecerse en la misma terminal antes de lanzar cualquier módulo que use R:

```powershell
$env:R_HOME = "C:\Program Files\R\R-4.6.0"      # ajustar a la versión instalada
$env:PATH = "C:\Program Files\R\R-4.6.0\bin\x64;$env:PATH"
$env:R_LIBS_USER = "$env:USERPROFILE\AppData\Local\R\win-library\4.6"
```

Sin esta configuración, R lanza el error `LoadLibrary failure: stats.dll` al intentar cargar el paquete `stats`.

### Menú principal (punto de entrada recomendado)

```powershell
.\.venv\Scripts\Activate.ps1
python -m braviz.applications.braviz_menu3
```

El menú arranca el servidor web (Tornado, puerto 8100) y el broker ZMQ. Desde él se lanzan todas las demás apps como subprocesos con mensajería automática.

### Subject Overview (directo)

```powershell
python -m braviz.applications.subject_overview
```

Argumentos opcionales:

```powershell
python -m braviz.applications.subject_overview <scenario_id> <broadcast_addr> <receive_addr>
# scenario_id = 0 → inicio limpio
# scenario_id > 0 → cargar escenario guardado con ese ID
# broadcast_addr / receive_addr → ZMQ del menú (se pasan automáticamente si se lanza desde el menú)
```

### ANOVA

```powershell
python -m braviz.applications.anova_task
```

Requiere R configurado en el PATH. Si falta el paquete `car`, la app muestra un mensaje claro en español en lugar de crashear.

### Linear Model

```powershell
python -m braviz.applications.lm_task
```

Requiere R configurado en el PATH. No necesita el paquete `arm` (fue eliminado; la estandarización se hace en Python).

### Mini dataset para desarrollo (sin disco KMC400)

Si no se tiene acceso al disco H:\kmc400, se puede crear un mini dataset con un solo paciente:

```powershell
python scripts/setup_mini_dataset.py
```

Esto crea la estructura de carpetas en `C:\Users\JUANITA\Tesis\mini_kmc400\` usando hardlinks al paciente 330 (0 bytes extra). Modifica automáticamente `kmc400_hosts.cfg` y `braviz.cfg`.

---

## 8. Módulo Subject Overview — nueva arquitectura MVC

Esta sección documenta la nueva arquitectura en detalle para quien deba extenderla.

### `data_service.py` — SubjectDataService

Único punto de acceso a datos. Encapsula `BravizAutoReader`. Todos sus métodos capturan excepciones y devuelven `None`/`[]`/`{}` si el dato no existe.

**Grupos de métodos:**

| Grupo | Métodos principales | Qué hace |
|---|---|---|
| Sujetos | `get_subjects()`, `get_subject_variables()` | Lista de IDs y variables clínicas |
| Imágenes | `get_image(subject, class, name, space)` | Carga volumen NIfTI → vtkImageData |
| Modelos 3D | `get_model(subject, structure, space)` | Segmentación FreeSurfer → vtkPolyData |
| Tractografía | `get_fibers(subject)`, `get_tracula(subject, bundle)` | Fibras DTI → vtkPolyData |
| Superficies | `get_surface(subject, hemi, name, scalar)` | Pial/white FreeSurfer con escalares |
| fMRI | `get_fmri_contour_image(subject, paradigm, contrast)` | Mapa de activación |
| Variables | `get_all_variables()`, `get_var_name(idx)`, `get_var_idx(name)` | Catálogo de variables |
| Escenarios | `load_scenario_data(id)`, `save_scenario(name, state, img)` | Persistencia de estados |
| Config | `get_default_subject()`, `get_default_variables()` | Lee `braviz.cfg` |

### `controller.py` — SubjectOverviewController

Lógica de negocio. No tiene widgets Qt.

**Estado interno:**

- `_current_subject`: sujeto actualmente mostrado
- `_previous_subject`: para "volver al anterior"
- `_frozen`: si está congelado (ignora mensajes ZMQ de cambio de sujeto)
- `_current_sample`: lista de sujetos de la muestra activa

**Métodos clave:**

| Método | Descripción |
|---|---|
| `initialize(subject, scenario)` | Arranca el estado inicial después de que la UI esté lista |
| `change_subject(new_id, broadcast)` | Cambia sujeto, notifica ZMQ, ordena actualización a View |
| `go_to_next_subject()` / `go_to_previous_subject()` | Navegación circular en la muestra |
| `toggle_freeze(frozen)` | Congela/descongela el sujeto ante mensajes ZMQ |
| `receive_message(msg)` | Procesa mensajes ZMQ entrantes |
| `get_state_dict()` | Serializa estado completo para guardar escenario |
| `load_scenario(state)` | Restaura un escenario guardado |

### `view.py` — SubjectOverviewView(QMainWindow)

Interfaz gráfica pura. Solo emite señales Qt; no accede a datos directamente.

**Señales emitidas:**

```python
subject_next_requested    = pyqtSignal()
subject_prev_requested    = pyqtSignal()
subject_id_entered        = pyqtSignal(str)
subject_selected_from_table = pyqtSignal(str)
subject_freeze_toggled    = pyqtSignal(bool)
save_scenario_requested   = pyqtSignal()
load_scenario_requested   = pyqtSignal()
```

**Pares get/apply para escenarios:** por cada panel existe `get_*_state()` / `apply_*_state()` que serializa/deserializa el estado del panel.

### `app.py` — wiring

```python
def create_app(server_broadcast=None, server_receive=None, scenario=None, subject=None):
    service = SubjectDataService()
    view = SubjectOverviewView(data_service=service, ...)
    controller = SubjectOverviewController(service, view, uid, ...)
    view.connect_controller(controller)
    # QTimer.singleShot(0) para diferir init hasta que VTK esté listo
    QtCore.QTimer.singleShot(0, lambda: controller.initialize(subject, scenario))
    return view
```

`QTimer.singleShot(0, ...)` es necesario porque `QVTKRenderWindowInteractor` requiere que la ventana Qt esté completamente construida antes de recibir datos.

---

## 9. Historial de migración por módulo

A continuación se registran los cambios realizados durante el proyecto de grado 2026-01, junto con la justificación de las decisiones técnicas adoptadas.

---

### 9.1 `braviz/readAndFilter/` — Capa de datos

#### nibabel API deprecada (presente en múltiples archivos)

| API antigua | API nueva | Archivos afectados |
|---|---|---|
| `img.get_data()` | `img.get_fdata()` o `np.asanyarray(img.dataobj)` | `kmc_abstract.py`, `kmc40.py`, `kmc400.py`, `filter_fibers.py`, `images.py`, `color_fibers.py`, `readDartelTransform.py`, `read_tensor.py`, `structure_metrics.py` |
| `img.get_affine()` | `img.affine` | Los mismos |
| `img.get_shape()` | `img.shape` | Los mismos |

`get_fdata()` devuelve float64. Se debe usar `np.asanyarray(img.dataobj)` cuando se requiera el dtype original del archivo.

#### `surfer_input.py` — Overflow uint8 en NumPy 2.0

En NumPy 2.0, las operaciones de bit-shift sobre `uint8` se hacen dentro del tipo y hacen overflow silencioso. El magic number de FreeSurfer se leía como `254` en vez de `16777214`.

```python
# ANTES (NumPy < 2.0: promovía automáticamente a tipo mayor)
b1, b2, b3 = np.fromfile(fobj, ">u1", 3)
return (b1 << 16) + (b2 << 8) + b3

# DESPUÉS
b1, b2, b3 = np.fromfile(fobj, ">u1", 3).astype(int)
return (b1 << 16) + (b2 << 8) + b3
```

#### `surfer_input.py` — bytes vs strings en Python 3

Los archivos binarios FreeSurfer se abren en modo `'rb'`. En Python 2, `bytes == str`; en Python 3 son tipos distintos. Las claves del diccionario quedaban como `b'cras'` en lugar de `'cras'`, causando `KeyError`.

```python
# ANTES
line = fobj.readline().split()
# DESPUÉS
line = fobj.readline().decode('ascii', errors='replace').split()
```

#### `filter_fibers.py` — VTK 9: `vtkExtractSelectedPolyDataIds` eliminada

Esta clase fue eliminada en VTK 9. Su reemplazo es `vtkExtractSelection`, que devuelve `vtkUnstructuredGrid` en lugar de `vtkPolyData`, por lo que se necesita un `vtkGeometryFilter` adicional para convertir:

```python
# DESPUÉS
extract_lines = vtk.vtkExtractSelection()
geom_filter = vtk.vtkGeometryFilter()
geom_filter.SetInputConnection(extract_lines.GetOutputPort())
cleaner.SetInputConnection(geom_filter.GetOutputPort())
```

#### `kmc_abstract.py` — Color FreeSurfer con fallback

Si una estructura tiene modelo 3D pero no está en la LUT, usar `.get()` con color gris por defecto en lugar de lanzar `KeyError`.

#### `kmc_abstract.py` — `pickle.loads` con blobs Python 2

Los bundles de tractografía están serializados con pickle de Python 2 y almacenados en SQLite como texto. En Python 3, `pickle.loads` exige bytes:

```python
if isinstance(data, str):
    data = data.encode("latin-1")  # latin-1 preserva valores de bytes de Python 2
checkpoints = pickle.loads(data)
```

#### `tabular_data.py` — Sujeto fantasma con ID negativo

Una importación pasada dejó un sujeto con ID `-2147483648` (`INT_MIN`) en la tabla `subjects`. Este valor es el que NumPy 2.x inserta cuando convierte `NaN` a entero. El sujeto no tiene datos en `var_values` pero aparecía en `get_subjects()` y causaba `KeyError` en toda la app.

```python
# ANTES
SELECT subject FROM subjects ORDER BY subject

# DESPUÉS
SELECT subject FROM subjects WHERE subject >= 0 ORDER BY subject
```

---

### 9.2 `braviz/interaction/r_functions.py` — Integración con R

#### rpy2 3.5+: `pandas2ri.activate()` deprecado

La conversión global `pandas2ri.activate()` fue eliminada en rpy2 ≥ 3.5. Se reemplazó por conversión explícita en el momento de pasar el DataFrame a R:

```python
def _assign_pandas_df_to_r(r_environment, name, pandas_df):
    with localconverter(default_converter + pandas2ri.converter):
        r_environment[name] = robjects.conversion.py2rpy(pandas_df)
```

Y para leer de R hacia pandas:

```python
with localconverter(default_converter + pandas2ri.converter):
    std_model = robjects.conversion.rpy2py(std_model)
```

#### `RRuntimeError` cambió de módulo

En rpy2 < 3.5: `from rpy2.rinterface import RRuntimeError`.  
En rpy2 ≥ 3.5: `from rpy2.rinterface_lib.embedded import RRuntimeError`.  
Además, rpy2 ahora lanza `PackageNotInstalledError` (importar de `rpy2.robjects.packages`) cuando falta un paquete R.

#### Eliminación de la dependencia del paquete R `arm`

El paquete `arm` fue archivado de CRAN en octubre de 2022. Su función `standardize()` implementaba la **estandarización de Gelman**: dividir variables continuas por 2 desviaciones estándar y centrar binarias. Como los valores de media y sigma ya se calculaban en Python en el diccionario `mean_sigma`, la estandarización ahora se aplica directamente sobre el DataFrame Python antes de pasarlo a R (`data_frame_scaled`). Consecuencias:
- Las variables binarias dejaron de pasarse como `factor()` a R (ahora son numéricas centradas).
- La lógica de parsing de nombres de coeficientes se simplificó (se eliminó la detección de prefijos `z.` y `c.` que `arm` añadía).

#### Fix de PATH de R DLLs en Windows

Cuando rpy2 inicializa R desde Python en Windows, R reescribe el `PATH` anteponiendo Rtools y removiendo `R_HOME/bin/x64`, donde viven `Rblas.dll`, `Rlapack.dll`, etc. (dependencias de `stats.dll`). Fix: añadir `R_HOME/bin/x64` al `os.environ["PATH"]` antes de importar `rpy2.rinterface`.

#### pandas 3: `dropna` con argumentos posicionales

```python
# ANTES (pandas < 3)
df.dropna(1, thresh=N)   # 1 = axis
# DESPUÉS
df.dropna(axis=1, thresh=N)
```

#### `fillna(method=)` deprecado en pandas 2.1

```python
# ANTES
df.fillna(method="pad", inplace=True)
# DESPUÉS
df.ffill(inplace=True)
```

---

### 9.3 `braviz/interaction/qt_models.py`

- `pd.Int64Index` eliminado en pandas 2.0 → usar `pd.Index` con check de dtype.
- `.to_native_types()` eliminado → `o.astype(str).tolist()`.
- `.get_values()` eliminado → `.to_numpy()`.
- `self.emit(QtCore.SIGNAL("DataChanged..."), ...)` PyQt4 → `self.dataChanged.emit(...)`.
- `DataFrameModel` ahora acepta `column_formatters: dict[str, Callable]` para formatear columnas específicas (usado por Linear Model para p-valores).

---

### 9.4 `braviz/interaction/qt_widgets.py`

- `cat.categories = [...]` eliminado en pandas 2.x (solo lectura) → `cat.rename_categories([...])`.
- `mouse_move_event_handler` reescrito: `PickEvent` ahora se construye con `ind` obtenido de `artist.contains(event)`.
- `QPalette.background()` eliminado en PyQt5 → `QPalette.window()`.

---

### 9.5 `braviz/interaction/qt_dialogs.py`

- `data.loc[self.sample]` reemplazado por `data.loc[data.index.intersection(self.sample)]` para no lanzar `KeyError` con claves faltantes (pandas ≥ 2.0).
- `QtGui.QToolTip` → `QtWidgets.QToolTip`.
- `format_p_value` helper para mostrar p-valores muy pequeños en notación científica en lugar de `0.000000`.

---

### 9.6 `braviz/interaction/sample_select.py`

- Eliminadas llamadas `self.connect(... QtCore.SIGNAL(...) ...)` de PyQt4.
- `SampleLoadDialog`: se reconectaron `accepted`/`rejected` manualmente y se añadió `_on_load_sample_ok` para encadenar `load_action()` + `accept()`.

---

### 9.7 `braviz/interaction/connection.py` — ZMQ bytes vs strings

En Python 2, `str == bytes`. En Python 3 son tipos distintos. pyzmq moderno rechaza `str` donde espera `bytes`:

```python
# ANTES
socket.setsockopt(zmq.SUBSCRIBE, "")
net_msg = json.dumps(msg)
socket.send(net_msg, zmq.DONTWAIT)

# DESPUÉS
socket.setsockopt(zmq.SUBSCRIBE, b"")
net_msg = json.dumps(msg).encode("utf-8")
socket.send(net_msg, zmq.DONTWAIT)
```

Afectaba a 4 clases de clientes (`MessageClient`, `PassiveMessageClient`, `GenericMessageClient`, `BlockingMessageClient`) y al `MessageServer`. Total: 8 correcciones.

---

### 9.8 `braviz/visualization/subject_viewer.py`

- `vtkCellTreeLocator.LazyEvaluationOn()` eliminado en VTK 9 (ahora es el comportamiento por defecto). Se eliminó la llamada.
- `log.error(e)` → `log.error(str(e))`.

---

### 9.9 `braviz/visualization/matplotlib_qt_widget.py`

| Línea/área | Problema | Solución |
|---|---|---|
| `pick()` | `FigureCanvasBase.pick()` eliminado en matplotlib 3.6 | `self.figure.pick(event)` |
| `.ix[]` | `.ix[]` eliminado en pandas 1.0 | `.loc[]` |
| `axes.color_cycle` | Eliminado en matplotlib 2.0 | `rcParams['axes.prop_cycle'].by_key()['color']` |
| `regplot()` | Primer arg posicional cambió en seaborn 0.12 | Pasar `x=`, `y=` como keywords |
| `tick_params` | Dejó de aceptar `'on'`/`'off'` en matplotlib 3.7 | `True`/`False` |
| `QPalette.background()` | Eliminado en PyQt5 | `QPalette.window()` |
| `_get_ci` | `sns.algo` y `sns.utils.ci` eliminados en seaborn 0.12 | Reimplementado con `numpy.random.default_rng` + `np.percentile` |
| `CoefficientsPlot.get_tooltip` | `series[int]` con índice de strings lanzaba `KeyError` en pandas 2.0 (antes hacía fallback posicional) | `series.iloc[i]` |
| `show_tooltip` | `QtGui.QToolTip` → `QtWidgets.QToolTip` | |
| `PickEvent` | Faltaba atributo `ind` | Tomar `ind` de `artist.contains(event)` |

---

### 9.10 `braviz/applications/lm_task.py` — Linear Model

| Cambio | Descripción |
|---|---|
| `QPixmap.grabWidget(widget)` → `widget.grab()` | Qt5: método movido al widget |
| `str(QFileDialog.getSaveFileName(...))` → unpack de tupla | PyQt5 devuelve `(path, filtro)`, no string |
| `df[col][idx] = val` → `df.loc[idx, col] = val` | Chained indexing prohibido en pandas 2.x |
| `df.loc[frozenset]` → `df.loc[df.index.intersection(sample)]` | `frozenset` no garantiza orden; pandas 2.0 lanza `KeyError` con claves faltantes |
| `msg.setIcon(msg.Warning)` → `QtGui.QMessageBox.Warning` | Acceso explícito al enum (necesario para futura migración a PyQt6) |
| Downcasting float→int en hue_var | Castear columna a `object` antes de asignar etiquetas |
| Imports explícitos de `braviz`, `braviz.utilities`, `braviz.readAndFilter` | Eliminada dependencia transitiva accidental |
| `format_p_value` + `column_formatters` | P-valores en notación científica cuando `p < 1e-4` |

---

### 9.11 `braviz/applications/anova_task.py`

- `QPixmap.grabWidget(self.plot)` → `self.plot.grab()`.

---

### 9.12 `braviz/applications/braviz_menu3.py`

- `from PyQt4` → `from PyQt5`.
- `QtGui.QMainWindow` → `QtWidgets.QMainWindow`, etc.
- `print(e.message)` → `print(str(e))`.
- Eliminada llamada a `update_guis()` en `__main__` (los `.py` de la UI ya están generados).

---

### 9.13 `braviz/interaction/generate_qt_guis.py`

Reescritura completa: `PyQt4.uic.compileUiDir()` no existe en PyQt5. Ahora llama a `pyuic5` como subproceso por cada archivo `.ui`. Falla silenciosamente si `pyuic5` no está en el PATH (los archivos `.py` ya están generados en el repositorio).

---

### 9.14 `braviz/interaction/qt_guis/` — archivos generados por Qt Designer

12 archivos migrados del patrón PyQt4 de señales al patrón PyQt5:

```python
# ANTES
QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL("accepted()"), Dialog.accept)

# DESPUÉS
self.buttonBox.accepted.connect(Dialog.accept)
```

Archivos migrados: `load_sub_sample_dialog.py`, `select_subsample_dialog.py`, `save_sample_dialog.py`, `save_scenario_dialog.py`, `load_scenario_dialog.py`, `save_fibers_bundle.py`, `save_logic_fibers_bundle.py`, `load_bundles_dialog.py`, `new_variable_dialog.py`, `new_sample_screen.py`, `rational_details_frame.py`, `rational_details_frame_filtering.py`.

Los archivos correspondientes a módulos pendientes (`fmri_explorer`, `build_roi`, `measure_task`, etc.) no fueron migrados y conservan el patrón PyQt4.

---

### 9.15 `braviz/readAndFilter/user_data_db_creation.py` y `user_data.py` — migración de BD

La tabla `subj_samples` en BDs antiguas no tiene la columna `sample_size`. Se añadió una función de migración automática `ensure_subj_samples_table_schema()` que hace `ALTER TABLE` y rellena la columna leyendo los blobs pickle existentes. Se llama automáticamente en cada arranque.

---

### 9.16 `braviz/utilities.py` — PYTHONPATH para subprocesos

`braviz` no está instalado como paquete pip. Los subprocesos lanzados por `launch_sub_process()` no heredaban `sys.path` y fallaban con `ModuleNotFoundError: No module named 'braviz'`. Fix: propagar `sys.path` al subproceso vía `PYTHONPATH`.

---

### 9.17 `braviz/readAndFilter/link_with_rdf.py`

Secuencia de escape inválida `'\I'` en Python 3.12+ emite `SyntaxWarning`. Fix: usar raw string `r'File\rdfqueries\IdAndNames'`.

---

### 9.18 `braviz/applications/subject_overview/__main__.py` (NUEVO)

Creado para poder ejecutar el paquete como módulo con `python -m braviz.applications.subject_overview`. Parsea argumentos ZMQ del menú principal.

---

## 10. Bugs conocidos y trabajo pendiente

### Bugs latentes conocidos (no corregidos)

| Severidad | Archivo | Línea | Bug |
|---|---|---|---|
| Bajo | `qt_models.py` | ~473 | `if is_real == 1` debería ser `if is_real is None or is_real:` — funciona por coincidencia bool↔int |
| Bajo | `r_functions.py` | ~567 | `std_model.index = data_frame.index` sin verificar longitudes — desalinearía si R dropea filas |
| Bajo | `lm_task.py` | ~849, 904 | `df += list` alinea por posición; frágil si cambia el orden de la muestra |

### Patrón `df.loc[sample]` pendiente de corregir en módulos no migrados

El mismo bug de pandas 2.0 (claves faltantes en `.loc[lista]`) existe en estos archivos. Cuando se migren, aplicar el patrón `df.loc[df.index.intersection(sample)]`:

| Archivo | Línea | Contexto |
|---|---|---|
| `applications/anova_task.py` | 282, 383 | ANOVA |
| `applications/correlations.py` | 114, 151 | Correlaciones |
| `applications/sample_overview.py` | 448 | Sample overview |
| `applications/fmri_explorer.py` | 446 | fMRI explorer |
| `interaction/qt_dialogs.py` | 521, 530, 564, 597 | `MultiPlotOutcomeSelectDialog` |
| `interaction/qt_models.py` | 1322 | `ContextVariablesModel` |
| `interaction/r_functions.py` | 113, 237, 374 | Ginni, ANOVA, LM |
| `visualization/d3_visualizations.py` | 605 | Visualizaciones D3 |

### Módulos pendientes de migrar (por orden de prioridad sugerido)

1. **`correlations.py`** — parcialmente tocado en semana 7; es el más cercano a listo.
2. **`fmri_explorer.py`** — muchas dependencias de `readAndFilter`; alto impacto.
3. **`build_roi.py`** — herramienta importante para definir regiones de interés.
4. **`measure_task.py`** / **`logic_bundles.py`** — menor prioridad.
5. **Exportadores** — reemplazar `savReaderWriter` por `pyreadstat`.
6. **`tornado_connection.py`** — migrar `@gen.coroutine` a `async/await` (deuda técnica, funciona actualmente).

---

## 11. Comandos útiles de diagnóstico

### Verificar sintaxis Python 3 de todos los archivos

```powershell
python -m compileall braviz/
```

### Buscar residuos de PyQt4

```powershell
# En todo el proyecto
rg "from PyQt4|import PyQt4" braviz/ --glob "*.py"
# Solo en qt_guis
rg "QObject\.connect.*SIGNAL" braviz/interaction/qt_guis/ --glob "*.py"
```

### Buscar patrones problemáticos de pandas 2.x

```powershell
# df.loc[sample] sin intersection (puede lanzar KeyError)
rg "\.loc\[self\.sample" braviz/ --glob "*.py"
rg "\.loc\[sample\]" braviz/ --glob "*.py"

# nibabel API deprecated (no debería quedar ninguno)
rg "get_affine\(\)|get_data\(\)|get_shape\(\)" braviz/ --glob "*.py"
```

### Verificar que los módulos del flujo principal importan

```powershell
python -c "from braviz.applications import braviz_menu3; print('OK menu')"
python -c "from braviz.applications import subject_overview; print('OK SO')"
python -c "from braviz.applications import anova_task; print('OK ANOVA')"
python -c "from braviz.applications import lm_task; print('OK LM')"
python -c "from braviz.interaction import r_functions; print('OK r_functions')"
```

### Diagnóstico de migración Python 2 → 3 (solo lectura, no modifica)

```powershell
python -m lib2to3 braviz/readAndFilter/
```

### Aplicar migración automática Python 2 → 3

```powershell
python -m lib2to3 -w braviz/readAndFilter/
# Eliminar backups después de verificar:
Get-ChildItem -Path "braviz\" -Filter "*.bak" -Recurse | Remove-Item -Force
```

### Script de migración PyQt4 → PyQt5 para qt_guis/

```powershell
# Solo diagnóstico:
python scripts/migrate_pyqt4_to_pyqt5.py

# Aplicar cambios:
python scripts/migrate_pyqt4_to_pyqt5.py --apply
```

---

## Documentación adicional

Los documentos técnicos detallados están en `documentos_tesis2026/`:

| Documento | Contenido |
|---|---|
| `MIGRACION_ANALISIS.md` | Análisis completo de todos los problemas de migración (línea base 2026) |
| `plan_desarrollo_braviz.md` | Plan de 8 semanas con división de trabajo |
| `informe_semanas_3_4.md` | Capa de datos + arquitectura MVC Subject Overview |
| `informe_semana_5.md` | Integración VTK 3D (9 bugs de migración) |
| `informe_semana_6.md` | Menú principal, ZMQ, tractografía, dataset KMC400 |
| `informe_semana_7.md` | Módulo ANOVA: rpy2, pandas 2, PyQt5, BD |
| `actualizacion_linear_model.md` | Módulo Linear Model: 6 fases de corrección |
| `comandos_juanita.md` | Comandos de diagnóstico y migración |

---

*Proyecto de grado 2026-01 — Juanita Gil y Felipe Carvajal. Universidad de los Andes.*

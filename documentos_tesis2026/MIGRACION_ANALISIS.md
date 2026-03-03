# Informe de Análisis de Migración — Braviz

**Fecha:** 18 de febrero de 2026  
**Versión del proyecto:** 3.0  
**Autor original:** Diego Angulo  
**Objetivo:** Migración completa de la aplicación a un entorno Python moderno

---

## Tabla de Contenidos

1. [Descripción General del Proyecto](#1-descripción-general-del-proyecto)
2. [Arquitectura del Sistema](#2-arquitectura-del-sistema)
3. [Tecnologías y Librerías Actuales](#3-tecnologías-y-librerías-actuales)
4. [Estado del Entorno Actual](#4-estado-del-entorno-actual)
5. [Análisis de Problemas por Tecnología](#5-análisis-de-problemas-por-tecnología)
   - 5.1 [PyQt4 → PyQt5](#51-pyqt4--pyqt5)
   - 5.2 [VTK 6 → VTK 9](#52-vtk-6--vtk-9)
   - 5.3 [Python 2 → Python 3 (Sintaxis)](#53-python-2--python-3-sintaxis)
   - 5.4 [NumPy 2.0 — Breaking Changes](#54-numpy-20--breaking-changes)
   - 5.5 [pandas — API Deprecada](#55-pandas--api-deprecada)
   - 5.6 [rpy2 — API Pre-3.0](#56-rpy2--api-pre-30)
   - 5.7 [Tornado — Async Legacy](#57-tornado--async-legacy)
   - 5.8 [Librerías Faltantes](#58-librerías-faltantes)
6. [Plan de Migración por Fases](#6-plan-de-migración-por-fases)
7. [Tabla de Riesgo General](#7-tabla-de-riesgo-general)

---

## 1. Descripción General del Proyecto

**Braviz** (Brain Data Interactive Visualization) es un framework de escritorio para **análisis visual interactivo de datos cerebrales**. Permite a investigadores y clínicos explorar neuroimágenes (MRI, fMRI, DTI), realizar análisis estadísticos y gestionar datos de múltiples sujetos en estudios longitudinales.

### Características principales

- Visualización 3D de volúmenes cerebrales, superficies y fibras de tractografía mediante VTK
- Visualización de activaciones fMRI superpuestas sobre anatomía
- Análisis estadísticos integrados: ANOVA, regresión lineal, correlaciones, Random Forest
- Constructor interactivo de Regiones de Interés (ROIs)
- Gestión de bundles de fibras DTI
- Visualizaciones web interactivas (coordenadas paralelas, histogramas) con D3.js
- Sistema de escenarios para guardar y restaurar estados de análisis
- Soporte para múltiples proyectos de investigación (KMC40, KMC400)
- Importación y exportación de datos clínicos (Excel, CSV, SPSS)

### Punto de entrada principal

```
braviz/applications/braviz_menu3.py
```

Este menú actúa como orquestador: arranca el servidor web (Tornado), el concentrador de mensajes (ZMQ), y desde él el usuario lanza las distintas aplicaciones del sistema.

---

## 2. Arquitectura del Sistema

El sistema está organizado en 4 capas:

```
┌─────────────────────────────────────────────────────────────────┐
│                     APLICACIONES (applications/)                │
│  Menú principal · Subject Overview · ANOVA · fMRI Explorer     │
│  Build ROI · Logic Bundles · Correlaciones · Mediciones         │
├──────────────────────────┬──────────────────────────────────────┤
│   INTERACCIÓN            │   VISUALIZACIÓN                      │
│   (interaction/)         │   (visualization/)                   │
│                          │                                      │
│  Widgets Qt personalizados│  VTK 3D (volúmenes, superficies,   │
│  Modelos Qt (MVC)        │  fibras)                             │
│  Diálogos y GUIs         │  matplotlib 2D (gráficos estadíst.) │
│  Mensajería ZMQ          │  D3.js (web interactivo)            │
│  Integración con R       │  fMRI overlay                        │
├──────────────────────────┴──────────────────────────────────────┤
│                  DATOS (readAndFilter/)                         │
│  Lectores NIfTI (nibabel) · Caché en memoria (psutil)          │
│  SQLite (metadatos clínicos) · Transformaciones de coordenadas  │
│  Filtros de fibras DTI · FreeSurfer · SPM / DARTEL             │
└─────────────────────────────────────────────────────────────────┘
                              │
                    BUS DE MENSAJES (ZMQ)
                              │
                    SERVIDOR WEB (Tornado)
                      puerto 8100
```

### Módulos secundarios

| Módulo | Propósito |
|--------|-----------|
| `braint/` | Visualizador alternativo con login (Tkinter), versiones 1.0–1.6 |
| `kernel/` | Gestión de ontologías RDF y consultas semánticas (RadLex) |
| `concept_tests/` | Tests y prototipos experimentales |

### Sistema de mensajería entre aplicaciones

Braviz no es una app monolítica. Cada ventana (ANOVA, overview, explorador fMRI...) es un proceso independiente que se comunica mediante ZMQ:

```
App 1 ──PUSH──▶ MessageServer ──PUB──▶ App 1
App 2 ──PUSH──▶ (braviz_menu3)──PUB──▶ App 2
App 3 ──PUSH──▶               ──PUB──▶ App 3
```

El servidor usa sockets PULL (recibe) + PUB (reenvía broadcast). Los clientes usan PUSH (envían) + SUB (reciben).

### Sistema de caché

El módulo `readAndFilter/cache.py` implementa una caché LRU con control de memoria vía `psutil`:

- Cada función lectora se puede decorar con `@cache_function`
- Si el proceso supera el límite de RAM configurado (~500 MB), elimina los objetos menos usados recientemente
- Para objetos VTK hace `DeepCopy()` al almacenar y recuperar (para evitar que se modifiquen externamente)
- Para objetos nibabel no los copia (tienen file descriptor asociado)

---

## 3. Tecnologías y Librerías Actuales

### Python

El proyecto fue desarrollado para **Python 2.7**. El entorno actual tiene **Python 3.9.12**, lo que genera incompatibilidades en todos los niveles.

### Stack completo

| Librería | Propósito en Braviz | Versión instalada |
|----------|---------------------|-------------------|
| **VTK** | Renderizado 3D (volúmenes, superficies, fibras) | 9.5.2 |
| **PyQt4** | Interfaz gráfica de usuario | **NO instalada** |
| **nibabel** | Lectura de neuroimágenes NIfTI (.nii, .nii.gz) | 5.3.3 |
| **NumPy** | Arrays numéricos, base de todo el procesamiento | 2.0.2 |
| **SciPy** | Algoritmos científicos complementarios | 1.13.1 |
| **pandas** | DataFrames para datos clínicos tabulares | 2.3.2 |
| **matplotlib** | Gráficos 2D estadísticos embebidos en Qt | 3.9.4 |
| **seaborn** | Visualizaciones estadísticas avanzadas | 0.13.2 |
| **PyZMQ** | Bus de mensajes entre aplicaciones | 27.0.2 |
| **psutil** | Monitoreo de memoria para el sistema de caché | 7.0.0 |
| **Tornado** | Servidor web para visualizaciones D3.js | 6.5.2 |
| **rpy2** | Puente Python ↔ R para análisis estadísticos | **NO instalada** |
| **xlrd** | Lectura de archivos Excel (.xls) | **NO instalada** |
| **xlsxwriter** | Escritura de archivos Excel (.xlsx) | **NO instalada** |
| **savReaderWriter** | Lectura de archivos SPSS (.sav) | **NO instalada** |

### Herramientas externas de neuroimagen

| Herramienta | Propósito |
|-------------|-----------|
| FreeSurfer | Segmentación y superficies corticales |
| SPM | Statistical Parametric Mapping (activaciones) |
| DARTEL | Transformaciones de normalización espacial |
| Tracula | Tractografía probabilística |

### Formatos de datos soportados

- **NIfTI** (.nii, .nii.gz) — imágenes volumétricas
- **FreeSurfer** (superficies, anotaciones, etiquetas)
- **VTK** (polydata, imágenes)
- **CSV, Excel** (.xls, .xlsx)
- **SPSS** (.sav)

---

## 4. Estado del Entorno Actual

### Librerías instaladas vs. requeridas

```
✅ vtk          9.5.2    (instalada, requiere ajuste de API)
✅ nibabel      5.3.3    (instalada, compatible)
✅ numpy        2.0.2    (instalada, tiene breaking changes propios)
✅ scipy        1.13.1   (instalada, compatible)
✅ pandas       2.3.2    (instalada, API cambiada)
✅ matplotlib   3.9.4    (instalada, ajustar backend Qt)
✅ seaborn      0.13.2   (instalada, compatible)
✅ pyzmq        27.0.2   (instalada, compatible)
✅ psutil       7.0.0    (instalada, compatible)
✅ tornado      6.5.2    (instalada, API actualizada)
❌ PyQt4        -        (NO EXISTE para Python 3 → instalar PyQt5)
❌ rpy2         -        (no instalada → instalar + ajustar API)
❌ xlrd         -        (no instalada → instalar)
❌ xlsxwriter   -        (no instalada → instalar)
❌ savReaderWriter -     (no instalada, abandonada → reemplazar por pyreadstat)
```

### Diagnóstico rápido

Con el entorno actual, la aplicación **no puede ejecutarse** por las siguientes razones bloqueantes:
1. `PyQt4` no existe en Python 3 — la interfaz gráfica entera falla al importar
2. La sintaxis Python 2 genera `NameError` en docenas de lugares (`xrange`, `unicode`, `cPickle`, etc.)
3. Los bindings `vtk.qt4` no existen en VTK 9
4. `rpy2` no está instalada — los módulos de análisis estadístico fallan al importar

---

## 5. Análisis de Problemas por Tecnología

---

### 5.1 PyQt4 → PyQt5

**Impacto:** 78 archivos afectados | ~500+ cambios individuales | **CRÍTICO**

PyQt4 no existe en Python 3. Hay que migrar a **PyQt5** (o alternativamente PySide6, aunque requeriría más trabajo por diferencias de API).

#### 5.1.1 — La gran división de `QtGui`

El cambio más masivo. En Qt4, casi todos los widgets vivían en `QtGui`. En Qt5, los widgets visuales se separaron en un módulo nuevo: `QtWidgets`.

```python
# ❌ PyQt4 (actual) — 78 archivos
from PyQt4 import QtGui, QtCore
QtGui.QMainWindow      # ventana principal
QtGui.QLabel           # etiqueta de texto
QtGui.QVBoxLayout      # layout vertical
QtGui.QApplication     # aplicación principal

# ✅ PyQt5 (destino)
from PyQt5 import QtWidgets, QtCore, QtGui
QtWidgets.QMainWindow  # → se mueve a QtWidgets
QtWidgets.QLabel       # → se mueve a QtWidgets
QtWidgets.QVBoxLayout  # → se mueve a QtWidgets
QtWidgets.QApplication # → se mueve a QtWidgets
QtGui.QColor           # permanece en QtGui (primitivo gráfico)
QtGui.QFont            # permanece en QtGui
QtGui.QPixmap          # permanece en QtGui
```

**Regla general:** Si es algo que se ve como *widget en pantalla* → va a `QtWidgets`. Si es algo *gráfico primitivo* (color, fuente, pincel, imagen) → permanece en `QtGui`.

#### 5.1.2 — `QString` eliminado

En PyQt4 existía un tipo propio `QString`. En PyQt5 desaparece completamente: Python `str` lo reemplaza. Todos los archivos generados por Qt Designer tienen este boilerplate que genera `AttributeError`:

```python
# ❌ PyQt4 (actual) — presente en 50+ archivos de qt_guis/
try:
    _fromUtf8 = QtCore.QString.fromUtf8   # AttributeError en Python 3
except AttributeError:
    def _fromUtf8(s):
        return s

# ✅ PyQt5 (destino) — simplificar a:
def _fromUtf8(s):
    return s
# (o directamente eliminar la función y usar los strings directamente)
```

#### 5.1.3 — `QVariant` eliminado

`QVariant` era el tipo genérico de Qt para transportar cualquier valor. En PyQt5 desaparece porque Python ya es dinámico. Afecta a `qt_models.py` y `qt_structures_model.py`:

```python
# ❌ PyQt4 (actual) — qt_models.py, 20+ métodos setData()
def setData(self, QModelIndex, QVariant, int_role=None):
    if QVariant == QtCore.Qt.Checked:
        ...

# ✅ PyQt5 (destino)
def setData(self, index, value, role=None):
    if value == QtCore.Qt.Checked:
        ...
```

#### 5.1.4 — `UnicodeUTF8` eliminado

Otro patrón presente en todos los archivos generados por Qt Designer:

```python
# ❌ PyQt4 (actual) — en todos los qt_guis/*.py (~50 archivos)
try:
    _encoding = QtGui.QApplication.UnicodeUTF8   # AttributeError en PyQt5
    def _translate(context, text, disambig):
        return QtGui.QApplication.translate(context, text, disambig, _encoding)
except AttributeError:
    def _translate(context, text, disambig):
        return QtGui.QApplication.translate(context, text, disambig)

# ✅ PyQt5 (destino) — simplificar a:
def _translate(context, text, disambig):
    return QtWidgets.QApplication.translate(context, text, disambig)
```

#### 5.1.5 — `QtWebKit` → `QtWebEngineWidgets`

`QtWebKit` fue eliminado en Qt5. Solo afecta a un archivo (`parallel_coordinates.py`), pero es importante porque es la ventana que muestra las coordenadas paralelas D3.js:

```python
# ❌ PyQt4 (actual) — parallel_coordinates.py
from PyQt4 import QtWebKit
self.webView = QtWebKit.QWebView(self.frame_2)

# ✅ PyQt5 (destino) — requiere instalar PyQtWebEngine por separado
from PyQt5 import QtWebEngineWidgets
self.webView = QtWebEngineWidgets.QWebEngineView(self.frame_2)
```

#### Resumen de cambios PyQt

| Tipo de cambio | Archivos afectados | Ocurrencias aprox. | Automatizable |
|---|---|---|---|
| Imports `from PyQt4` | 80 | ~150 | Sí |
| Widgets `QtGui` → `QtWidgets` | 80 | ~500 | Sí |
| `QString` eliminado (boilerplate) | 50 | ~100 | Sí |
| `QVariant` eliminado | 5 | ~20 | Parcial |
| `UnicodeUTF8` eliminado | 50 | ~100 | Sí |
| `QtWebKit` → `QtWebEngineWidgets` | 1 | 3 | No |

---

### 5.2 VTK 6 → VTK 9

**Impacto:** 3–7 archivos afectados | **CRÍTICO (bloqueante de visualización)**

#### 5.2.1 — Binding VTK-Qt renombrado

El módulo de integración VTK con Qt cambió de nombre entre VTK 6 y VTK 9:

```python
# ❌ VTK 6 (actual) — subject_viewer.py, checkerboard_view.py
from vtk.qt4.QVTKRenderWindowInteractor import QVTKRenderWindowInteractor

# ✅ VTK 9 (destino)
from vtkmodules.qt.QVTKRenderWindowInteractor import QVTKRenderWindowInteractor
```

#### 5.2.2 — Backend matplotlib para Qt

Los imports del canvas matplotlib también deben actualizarse:

```python
# ❌ PyQt4 (actual) — matplotlib_qt_widget.py, fmri_timeseries.py, qt_widgets.py
from matplotlib.backends.backend_qt4agg import FigureCanvasQTAgg

# ✅ PyQt5 (destino)
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
```

Archivos afectados: `matplotlib_qt_widget.py`, `fmri_timeseries.py`, `qt_widgets.py`, `correlations.py`.

---

### 5.3 Python 2 → Python 3 (Sintaxis)

**Impacto:** ~35 archivos | Errores garantizados de `NameError` o `AttributeError` en runtime

#### 5.3.1 — `xrange()` eliminado (~80 ocurrencias, 25+ archivos)

```python
# ❌ Python 2 (actual)
for i in xrange(n):   # NameError: name 'xrange' is not defined

# ✅ Python 3 (destino)
for i in range(n):    # range() en Python 3 ya es lazy, como xrange
```

Archivos más afectados: `color_fibers.py`, `filter_fibers.py`, `surfer_input.py`, `simple_vtk.py`, `r_functions.py`, `qt_models.py`.

#### 5.3.2 — `dict.iteritems/itervalues/iterkeys()` eliminados (~120 ocurrencias, 30+ archivos)

```python
# ❌ Python 2 (actual)
for k, v in my_dict.iteritems():    # AttributeError
for v in my_dict.itervalues():
for k in my_dict.iterkeys():

# ✅ Python 3 (destino)
for k, v in my_dict.items():        # .items() ahora es lazy en Python 3
for v in my_dict.values():
for k in my_dict.keys():
```

#### 5.3.3 — `unicode()` eliminado (~50 ocurrencias, 15+ archivos)

```python
# ❌ Python 2 (actual)
unicode(var_name)   # NameError: name 'unicode' is not defined

# ✅ Python 3 (destino)
str(var_name)       # En Python 3, str ya es unicode
```

#### 5.3.4 — `basestring` eliminado (~6 ocurrencias)

```python
# ❌ Python 2 (actual)
isinstance(x, basestring)   # NameError

# ✅ Python 3 (destino)
isinstance(x, str)
```

#### 5.3.5 — `itertools.izip` eliminado (~22 archivos)

```python
# ❌ Python 2 (actual)
from itertools import izip
for a, b in izip(lista1, lista2):   # ImportError: cannot import name 'izip'

# ✅ Python 3 (destino)
for a, b in zip(lista1, lista2):    # zip() nativo ya es lazy
```

#### 5.3.6 — `cPickle` eliminado (~4 archivos)

```python
# ❌ Python 2 (actual)
import cPickle                              # ModuleNotFoundError
cPickle.dump(data, f, -1)
scn = cPickle.loads(str(res))

# ✅ Python 3 (destino)
import pickle
pickle.dump(data, f, -1)
scn = pickle.loads(res)
```

#### 5.3.7 — `buffer()` eliminado (relacionado con cPickle y SQLite)

```python
# ❌ Python 2 (actual) — user_data.py
scenario_data = buffer(cPickle.dumps(scenario_data))   # NameError: buffer no existe

# ✅ Python 3 (destino)
scenario_data = pickle.dumps(scenario_data)            # bytes directamente
```

#### 5.3.8 — `cStringIO` eliminado (~2 archivos)

```python
# ❌ Python 2 (actual)
from cStringIO import StringIO   # ModuleNotFoundError

# ✅ Python 3 (destino)
from io import StringIO          # o BytesIO si se trabaja con bytes
```

#### 5.3.9 — `raw_input()` eliminado (~4 ocurrencias)

```python
# ❌ Python 2 (actual) — braviz_menu3.py, braviz_menu2.py
raw_input("Press enter to continue")   # NameError

# ✅ Python 3 (destino)
input("Press enter to continue")
```

#### 5.3.10 — División entera implícita (bug silencioso, varios archivos)

Este es el problema más peligroso porque **no genera excepción**, sino resultados incorrectos:

```python
# ❌ Python 2 (actual)
mid = (a + b) / 2    # En Python 2 con enteros: resultado entero ✓

# ⚠️ Python 3 — comportamiento diferente
mid = (a + b) / 2    # En Python 3: resultado float → falla si se usa como índice

# ✅ Python 3 (destino) — explícito
mid = (a + b) // 2   # División entera explícita
```

Los archivos con `from __future__ import division` ya están protegidos contra este problema, pero hay que verificar que todos los cálculos de índices sean correctos.

#### Resumen cambios sintaxis Python 3

| Patrón Python 2 | Archivos | Ocurrencias | Dificultad |
|---|---|---|---|
| `xrange()` | 25+ | ~80 | Fácil |
| `dict.iteritems/values/keys()` | 30+ | ~120 | Fácil |
| `unicode()` | 15+ | ~50 | Fácil |
| `basestring` | 5 | ~6 | Fácil |
| `itertools.izip` | 22 | ~22 | Fácil |
| `cPickle` | 4 | ~15 | Media |
| `buffer()` | 2 | ~3 | Media |
| `cStringIO` | 2 | ~2 | Fácil |
| `raw_input()` | 2 | ~4 | Fácil |
| División entera `/` vs `//` | Varios | Desconocido | Alta (silencioso) |

---

### 5.4 NumPy 2.0 — Breaking Changes

**Impacto:** ~10 archivos | Errores de `AttributeError` en runtime

NumPy 2.0 eliminó los alias de tipos que eran sinónimos de los tipos Python nativos.

#### 5.4.1 — Aliases de tipos eliminados

```python
# ❌ NumPy antiguo (actual)
np.zeros((n,), np.bool)             # AttributeError: module 'numpy' has no attr 'bool'
np.zeros((n, 5), np.int)            # AttributeError
np.arange(0, n, dtype=np.float)     # AttributeError
arr.astype(np.object)               # AttributeError
arr.astype(np.str)                  # AttributeError

# ✅ NumPy 2.0 (destino)
np.zeros((n,), dtype=bool)
np.zeros((n, 5), dtype=np.int64)    # especificar tamaño explícitamente
np.arange(0, n, dtype=np.float64)
arr.astype(object)
arr.astype(str)
```

Archivos afectados: `surfer_input.py`, `filter_fibers.py`, `fmri_timeseries.py`, `sample_select.py`, `descriptors.py`, `images.py`.

#### 5.4.2 — `.tostring()` renombrado a `.tobytes()`

```python
# ❌ NumPy antiguo (actual) — images.py, líneas 108 y 146
dstring = d.flatten(order='F').tostring()   # DeprecationWarning → eliminado en NumPy 2

# ✅ NumPy 2.0 (destino)
dstring = d.flatten(order='F').tobytes()
```

Este cambio es especialmente importante porque ocurre en la función de conversión NIfTI → VTK, que es la base de toda la visualización de imágenes.

---

### 5.5 pandas — API Deprecada

**Impacto:** ~5 archivos | Errores de `AttributeError` en runtime

#### 5.5.1 — `pd.np` eliminado

```python
# ❌ pandas antiguo (actual) — tabular_data.py
data[var] = col.astype(pd.np.float64)   # AttributeError: module 'pandas' has no attr 'np'

# ✅ pandas moderno (destino)
import numpy as np
data[var] = col.astype(np.float64)
```

#### 5.5.2 — `pandas.io.sql` → `pandas.read_sql`

```python
# ❌ pandas antiguo (actual) — tabular_data.py
from pandas.io import sql
sql.read_sql("SELECT ...", conn, coerce_float=True)

# ✅ pandas moderno (destino)
import pandas as pd
pd.read_sql("SELECT ...", conn)         # coerce_float fue deprecado
```

#### 5.5.3 — `coerce_float` deprecado en `read_sql`

El parámetro `coerce_float=True` en `read_sql` está deprecado y ya no se acepta en versiones recientes.

---

### 5.6 rpy2 — API Pre-3.0

**Impacto:** 1 archivo (`r_functions.py`) | Toda la funcionalidad estadística

El módulo `r_functions.py` implementa los análisis estadísticos del proyecto usando R como motor de cálculo: ANOVA, regresión lineal normalizada e índices de importancia de variables (Gini/Random Forest).

#### 5.6.1 — `pandas2ri.activate()` deprecado

```python
# ❌ rpy2 < 3.0 (actual) — r_functions.py
from rpy2.robjects import pandas2ri
pandas2ri.activate()                   # API antigua, eliminada en rpy2 3.x

# ✅ rpy2 3.x (destino) — conversión explícita
from rpy2.robjects import pandas2ri, default_converter
from rpy2.robjects.conversion import localconverter

with localconverter(default_converter + pandas2ri.converter):
    r_df = robjects.conversion.py2rpy(pandas_df)
```

#### 5.6.2 — Acceso a resultados de R

La forma de acceder a elementos de objetos R con `rx2()` y `rx()` tuvo cambios menores en rpy2 3.x que requieren verificación:

```python
# Actual — puede variar en rpy2 3.x
imp = fit.rx2("importance")
imp_v[i] = imp.rx(i + 1, column_index)[0]
```

---

### 5.7 Tornado — Async Legacy

**Impacto:** 2 archivos | El servidor web funciona pero con código obsoleto

Tornado 6.x sigue siendo compatible con `@tornado.gen.coroutine` + `yield`, pero la forma moderna y recomendada es `async/await` nativo de Python 3:

```python
# ❌ Tornado antiguo (actual) — tornado_connection.py
@tornado.gen.coroutine
def get(self, *args, **kwargs):
    self.future = self.message_handler.wait_for_message()
    msg = yield self.future               # yield como await
    self.write({"message": msg})

# ✅ Tornado moderno (destino)
async def get(self, *args, **kwargs):
    self.future = self.message_handler.wait_for_message()
    msg = await self.future               # sintaxis nativa Python 3
    self.write({"message": msg})
```

Esto no es estrictamente bloqueante (Tornado 6 mantiene compatibilidad hacia atrás), pero es una mejora importante de legibilidad y rendimiento.

---

### 5.8 Librerías Faltantes

#### savReaderWriter → pyreadstat

`savReaderWriter` es una librería para leer archivos SPSS prácticamente abandonada. El reemplazo moderno y activamente mantenido es `pyreadstat`:

```python
# ❌ Actual — parse_spss_file.py
import savReaderWriter
reader = savReaderWriter.SavReader(file_name, ioUtf8=False)

# ✅ Moderno
import pyreadstat
df, meta = pyreadstat.read_sav(file_name)
```

#### xlrd, xlsxwriter

Estas librerías están mencionadas en `setup.py` pero no se encontraron imports activos en el código. Hay que verificar si se necesitan y, en caso afirmativo, instalarlas. Alternativa moderna para ambas: usar `openpyxl` (lectura y escritura de `.xlsx`).

---

## 6. Plan de Migración por Fases

### Fase 1 — Correcciones automáticas de sintaxis Python 3
**Archivos afectados:** ~35 | **Automatizable con `2to3`**  
**Tiempo estimado:** 1–2 días

Cambios a realizar:
- `xrange()` → `range()`
- `dict.iteritems/itervalues/iterkeys()` → `.items()/.values()/.keys()`
- `unicode()` → `str()`
- `basestring` → `str`
- `itertools.izip` → `zip()`
- `cPickle` → `pickle`
- `buffer()` → (eliminar, usar `bytes` directamente)
- `cStringIO` → `io.StringIO`
- `raw_input()` → `input()`
- `print stmt` → `print()`
- `.has_key()` → `in`

> La herramienta `2to3` (incluida en Python) puede hacer la mayoría de estos cambios automáticamente. Después hay que revisar manualmente los casos de división entera.

### Fase 2 — NumPy 2.0 y pandas
**Archivos afectados:** ~10 | **Parcialmente automatizable**  
**Tiempo estimado:** 1 día

Cambios a realizar:
- `np.bool` → `bool`
- `np.int` → `np.int64`
- `np.float` → `np.float64`
- `np.object` → `object`
- `np.str` → `str`
- `.tostring()` → `.tobytes()`
- `pd.np` → `np` (con import explícito)
- `from pandas.io import sql` + `sql.read_sql()` → `pd.read_sql()`
- Eliminar `coerce_float=True`

### Fase 3 — PyQt4 → PyQt5
**Archivos afectados:** ~80 | **Mayoría automatizable con script**  
**Tiempo estimado:** 3–5 días

Cambios a realizar:
1. Instalar PyQt5: `pip install PyQt5 PyQtWebEngine`
2. Reemplazar todos los imports `from PyQt4` → `from PyQt5`
3. Mover widgets de `QtGui` → `QtWidgets`
4. Eliminar boilerplate de `QString` y `UnicodeUTF8` en archivos de Qt Designer
5. Actualizar firmas de `setData()` eliminando `QVariant`
6. Migrar `QtWebKit` → `QtWebEngineWidgets` en `parallel_coordinates.py`

### Fase 4 — VTK y matplotlib Qt binding
**Archivos afectados:** ~7 | **Cambios puntuales y directos**  
**Tiempo estimado:** Medio día

Cambios a realizar:
- `from vtk.qt4.QVTKRenderWindowInteractor` → `from vtkmodules.qt.QVTKRenderWindowInteractor`
- `from matplotlib.backends.backend_qt4agg` → `from matplotlib.backends.backend_qt5agg`

### Fase 5 — rpy2 3.x
**Archivos afectados:** 1 (`r_functions.py`) | **Requiere refactorización manual**  
**Tiempo estimado:** 1–2 días

Cambios a realizar:
1. Instalar rpy2: `pip install rpy2`
2. Instalar paquetes R necesarios: `car`, `randomForest`, `arm`
3. Migrar `pandas2ri.activate()` al nuevo patrón de `localconverter`
4. Verificar y ajustar acceso a objetos R con `rx2()` y `rx()`
5. Probar las tres funciones: `calculate_anova()`, `calculate_normalized_linear_regression()`, `calculate_ginni_index()`

### Fase 6 — Tornado async/await
**Archivos afectados:** 2 | **Refactorización menor**  
**Tiempo estimado:** Medio día

Cambios a realizar:
- Convertir `@tornado.gen.coroutine` + `yield` → `async def` + `await`
- En `tornado_connection.py` y `braviz_web_server.py`

### Fase 7 — Reemplazar savReaderWriter
**Archivos afectados:** 1 (`parse_spss_file.py`) | **Cambio de librería**  
**Tiempo estimado:** Medio día

Cambios a realizar:
1. Instalar `pyreadstat`: `pip install pyreadstat`
2. Reescribir la lógica de `parse_spss_file.py` con la nueva API
3. Verificar que los datos importados sean equivalentes

### Fase 8 — Pruebas integrales y corrección de regresiones
**Tiempo estimado:** 3–5 días

- Ejecutar la aplicación completa y verificar cada módulo
- Probar cada aplicación individual (ANOVA, fMRI explorer, build ROI, etc.)
- Verificar la visualización 3D de cada tipo de dato (volúmenes, superficies, fibras)
- Verificar el servidor web y las visualizaciones D3.js
- Verificar importación/exportación de datos

---

## 7. Tabla de Riesgo General

### Clasificación de problemas

| Categoría | Tipo | Descripción | Nivel de riesgo |
|---|---|---|---|
| **BLOQUEANTES** | Runtime error | PyQt4 no instalable en Python 3 | 🔴 Crítico |
| **BLOQUEANTES** | Runtime error | `xrange`, `unicode`, `cPickle`, `izip`, etc. | 🔴 Crítico |
| **BLOQUEANTES** | Runtime error | `vtk.qt4` binding no existe en VTK 9 | 🔴 Crítico |
| **BLOQUEANTES** | Runtime error | `np.bool`, `np.int`, `np.float` eliminados | 🔴 Crítico |
| **BLOQUEANTES** | Runtime error | `pd.np` eliminado | 🔴 Crítico |
| **FUNCIONALIDAD** | ImportError | rpy2 no instalada → análisis estadísticos inoperativos | 🟠 Alto |
| **FUNCIONALIDAD** | ImportError | savReaderWriter no instalada → importar SPSS inoperativo | 🟡 Medio |
| **SILENCIOSOS** | Bug lógico | División entera `/` vs `//` → resultados incorrectos | 🟠 Alto |
| **SILENCIOSOS** | Bug lógico | pickle Python 2 vs Python 3 (incompatibilidad de datos guardados) | 🟠 Alto |
| **DEUDA TÉCNICA** | Obsolescencia | `@tornado.gen.coroutine` → funciona pero es legacy | 🟢 Bajo |
| **DEUDA TÉCNICA** | Obsolescencia | `rpy2` API pre-3.0 → funciona si se instala versión antigua | 🟡 Medio |

### Estimación de esfuerzo total

| Fase | Duración estimada | Riesgo de regresión |
|---|---|---|
| 1 — Sintaxis Python 3 | 1–2 días | Bajo |
| 2 — NumPy 2.0 / pandas | 1 día | Bajo |
| 3 — PyQt4 → PyQt5 | 3–5 días | Medio-Alto |
| 4 — VTK + matplotlib Qt | 0.5 días | Bajo |
| 5 — rpy2 3.x | 1–2 días | Medio |
| 6 — Tornado async | 0.5 días | Bajo |
| 7 — savReaderWriter | 0.5 días | Bajo |
| 8 — Pruebas integrales | 3–5 días | — |
| **TOTAL** | **~12–18 días hábiles** | |

---

*Documento generado el 18/02/2026 como parte del proceso de modernización del proyecto Braviz.*

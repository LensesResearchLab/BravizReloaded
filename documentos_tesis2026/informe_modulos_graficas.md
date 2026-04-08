# Informe Técnico — Migración de Módulos de Gráficas y Estadística
## Correlaciones, Coordenadas Paralelas, ANOVA, Modelo Lineal, Sample Overview y Export Vars

**Proyecto:** BravizReloaded — Plataforma de análisis visual interactivo de datos cerebrales  
**Período:** Post Semana 6 (mar 2026)  
**Desarrolladores:** Felipe  
**Entorno:** Python 3.13.7, PyQt5 5.15.11, matplotlib 3.10.8, seaborn 0.13.2, pandas 3.0.1, scipy 1.17.1

---

## Contexto

Tras completar la migración del Subject Overview y el menú principal en las semanas 3–6, se procedió a evaluar y migrar los módulos de análisis estadístico y visualización de datos que forman parte del menú principal de BravizReloaded. Estos módulos permiten al investigador explorar relaciones entre variables clínicas y neuroimagen sin necesidad de cargar datos 3D.

Los módulos identificados para migración fueron:

| Módulo | Archivo | Dependencia principal |
|---|---|---|
| Export Variables | `export_vars.py` | PyQt5, tabular_data |
| Parallel Coordinates | `parallel_coordinates_app.py` | PyQt5, QtWebEngine, Tornado |
| ANOVA | `anova_task.py` | PyQt5, rpy2, seaborn |
| Modelo Lineal | `lm_task.py` | PyQt5, rpy2, matplotlib |
| Correlaciones | `correlations.py` | PyQt5, matplotlib, seaborn, scipy |
| Sample Overview | `sample_overview.py` | PyQt5, VTK, matplotlib |

---

## Diagnóstico previo a la migración

Se realizó una auditoría automatizada de todos los archivos para identificar exactamente qué debía corregirse en cada uno:

### Problemas comunes a todos los módulos

| Problema | Descripción | Archivos afectados |
|---|---|---|
| `PyQt4` imports | Todos usaban `PyQt4.QtGui`, `PyQt4.QtCore` | Todos |
| `set_pyqt_api_2()` | Función de compatibilidad PyQt4 obsoleta | Todos |
| `e.message` | Atributo removido en Python 3 | `anova_task`, `lm_task`, `sample_overview` |
| `.get_values()` | API pandas deprecada (removida en 2.0) | `anova_task`, `lm_task`, `correlations`, `sample_overview` |
| `pandas .ix[]` | Indexador removido en pandas 1.0 | `sample_overview` |

### Problemas específicos por módulo

| Módulo | Problema específico |
|---|---|
| `correlations.py` | `matplotlib.use("Qt4Agg")`, `backend_qt4agg`, `sns.corrplot` (removido en seaborn 0.12), `axes.color_cycle` (removido en matplotlib 3.x), `sns.regplot` con API posicional antigua, `plt.*` global en figura embebida en Qt |
| `parallel_coordinates_app.py` | GUI usaba `QtWebKit.QWebView` (removido en PyQt5) |
| `sample_overview.py` | 14 ocurrencias de `e.message`, 5 ocurrencias de `.ix[]` |

---

## Migración realizada

### 1. `export_vars.py` — Trivial

**Cambios:**
- `from PyQt4 import QtGui` → `from PyQt5 import QtWidgets as QtGui`
- Eliminado `set_pyqt_api_2()`

No requirió ningún otro cambio. El módulo usa únicamente diálogos de archivos y acceso a `tabular_data`.

---

### 2. `parallel_coordinates_app.py` + GUI `parallel_coordinates.py`

**Cambios en `parallel_coordinates_app.py`:**
- `import PyQt4.QtGui as QtGui` / `import PyQt4.QtCore as QtCore` → `from PyQt5 import QtWidgets as QtGui` / `from PyQt5 import QtCore`
- Eliminado `set_pyqt_api_2()`

**Cambios en `braviz/interaction/qt_guis/parallel_coordinates.py`:**

El cambio más relevante fue la migración del componente de visualización web:

```python
# Antes (PyQt4 / QtWebKit — removido en PyQt5)
self.webView = QtWebKit.QWebView(self.frame_2)

# Después (PyQt5 / QtWebEngine)
self.webView = QtWebEngineWidgets.QWebEngineView(self.frame_2)
```

`QWebView` de `QtWebKit` fue removido completamente en PyQt5. Su reemplazo es `QWebEngineView` de `QtWebEngineWidgets`, que usa Chromium como motor de renderizado. Este módulo carga visualizaciones D3.js servidas localmente por Tornado, por lo que el cambio es transparente para la funcionalidad.

---

### 3. `anova_task.py`

**Cambios:**
- `PyQt4` → `PyQt5` (imports de `QtGui`, `QtCore`, `QMainWindow`)
- Eliminado `set_pyqt_api_2()`
- `e.message` → `str(e)` (línea 319)
- `.get_values()` → `.to_numpy()` en 5 ocurrencias (líneas 432–465)

```python
# Antes
msg.setText(str(e.message))
data[self.outcome_var_name][...].get_values()

# Después
msg.setText(str(e))
data[self.outcome_var_name][...].to_numpy()
```

**Nota:** Este módulo depende de `rpy2` para ejecutar modelos ANOVA en R. Requiere que R esté instalado en el sistema y que la variable `R_HOME` sea accesible. Ver sección de dependencias externas.

---

### 4. `lm_task.py` (Modelo Lineal)

**Cambios:**
- `PyQt4` → `PyQt5`
- Eliminado `set_pyqt_api_2()`
- `e.message` → `str(e)` (línea 294)
- `.get_values()` → `.to_numpy()` en 2 ocurrencias (líneas 776, 929)

Al igual que `anova_task.py`, depende de `rpy2` para ajustar modelos lineales mixtos en R.

---

### 5. `correlations.py` — El más complejo

Este módulo fue el que requirió más trabajo por acumular múltiples APIs deprecadas de distintas librerías.

#### 5.1 Imports y backend de matplotlib

```python
# Antes
matplotlib.use("Qt4Agg")
from matplotlib.backends.backend_qt4agg import FigureCanvasQTAgg as FigureCanvas

# Después
matplotlib.use("Qt5Agg")
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
```

#### 5.2 Figura embebida en Qt — error con pyplot global

**Error encontrado en ejecución:**
```
ValueError: The passed figure is not managed by pyplot
```

**Causa:** Cuando se usa `FigureCanvas` embebido en una ventana Qt, la figura creada con `plt.subplots()` no está registrada en el estado global de pyplot. Por lo tanto, llamadas como `plt.sca()`, `plt.clf()`, `plt.axes()` y `plt.tight_layout()` lanzan `ValueError`.

**Solución:** Crear la figura directamente con `matplotlib.figure.Figure` (sin pyplot) y operar siempre sobre `self.f` y `self.ax`:

```python
# Antes — crea figura via pyplot (falla en modo embebido)
self.f, self.ax = plt.subplots(figsize=(9, 9))
plt.tight_layout()
super().__init__(self.f)

# Después — crea figura independiente
from matplotlib.figure import Figure
self.f = Figure(figsize=(9, 9))
self.ax = self.f.add_subplot(111)
super().__init__(self.f)
```

Y todas las referencias a `plt.*` dentro de los métodos:

```python
# Antes
plt.sca(self.ax)
plt.clf()
self.ax = plt.axes()
plt.tight_layout()
plt.scatter([x], [y], ...)

# Después
self.f.clear()
self.ax = self.f.add_subplot(111)
self.f.tight_layout()
self.ax.scatter([x], [y], ...)
```

Este patrón se aplicó en ambas clases del módulo: `CorrelationMatrixFigure` y `RegFigure`.

#### 5.3 `sns.corrplot` → `sns.heatmap`

`sns.corrplot` fue removido en seaborn 0.12. Se reemplazó por `sns.heatmap` con máscara triangular para reproducir el comportamiento original de mostrar solo la mitad superior de la matriz de correlación:

```python
# Antes (seaborn < 0.12, removido)
sns.corrplot(self.df, annot=False, sig_stars=True, cmap_range="full",
             diag_names=False, sig_corr=False, cmap=self.cmap, ax=self.ax, cbar=True)

# Después (seaborn >= 0.12)
corr = self.df.corr()
mask = np.tril(np.ones_like(corr, dtype=bool))
sns.heatmap(corr, mask=mask, annot=False, cmap=self.cmap, ax=self.ax,
            cbar=True, vmin=-1, vmax=1, square=True, linewidths=0.5)
```

#### 5.4 `axes.color_cycle` → `axes.prop_cycle`

```python
# Antes (matplotlib < 2.0, removido)
current_color = matplotlib.rcParams["axes.color_cycle"][0]

# Después
current_color = matplotlib.rcParams["axes.prop_cycle"].by_key()["color"][0]
```

#### 5.5 `sns.regplot` — API posicional deprecada

```python
# Antes (seaborn < 0.12, posicional)
sns.regplot(x_name, y_name, df2, ax=self.ax, scatter_kws={"picker": 5})

# Después (seaborn >= 0.12, keyword obligatorio)
sns.regplot(x=x_name, y=y_name, data=df2, ax=self.ax, scatter_kws={"picker": 5})
```

#### 5.6 `scipy.stats.linregress` — ya no acepta matriz 2D

**Error encontrado en ejecución:**
```
TypeError: linregress() missing 1 required positional argument: 'y'
```

En scipy moderno, `linregress` ya no acepta una matriz `(n, 2)` como único argumento:

```python
# Antes (scipy < 1.9)
mat = np.column_stack((x_vals, y_vals))
mat = mat[np.all(np.isfinite(mat), 1), ]
m, b, r, p, e = scipy.stats.linregress(mat)

# Después
m, b, r, p, e = scipy.stats.linregress(mat[:, 0], mat[:, 1])
```

#### 5.7 `tick_params` — strings `'on'`/`'off'` deprecados

```python
# Antes
self.ax.tick_params('y', left='off', right='off', labelleft='off')

# Después
self.ax.tick_params('y', left=False, right=False, labelleft=False)
```

#### 5.8 Validación de límites en el heatmap

**Error encontrado en ejecución:**
```
IndexError: index 8 is out of bounds for axis 0 with size 8
```

`sns.heatmap` extiende los ejes ligeramente más allá del rango de las columnas. Al mover el mouse por el borde del gráfico, el índice redondeado puede ser igual a `n` (fuera de rango). Se añadió validación en `get_tooltip_message` y `square_clicked`:

```python
# Antes — sin validación de bounds
x_int, y_int = int(round(event.xdata)), int(round(event.ydata))
if y_int <= x_int:
    return
x_name, y_name = self.df.columns[x_int], self.df.columns[y_int]  # IndexError

# Después
x_int, y_int = int(round(event.xdata)), int(round(event.ydata))
n = len(self.df.columns)
if x_int < 0 or y_int < 0 or x_int >= n or y_int >= n:
    return
if y_int <= x_int:
    return
x_name, y_name = self.df.columns[x_int], self.df.columns[y_int]
```

---

### 6. `sample_overview.py` — El más extenso

**Cambios:**
- `from PyQt4 import QtGui` / `from PyQt4 import QtCore` → `from PyQt5 import QtWidgets as QtGui` / `from PyQt5 import QtCore`
- Eliminado `set_pyqt_api_2()`
- **14 ocurrencias** de `e.message` → `str(e)`
- **5 ocurrencias** de `pandas .ix[` → `.loc[`

```python
# Antes
self.statusBar().showMessage(e.message, 1000)
log.warning(e.message)
level = self.scalar_data.ix[subj, self.nominal_name]

# Después
self.statusBar().showMessage(str(e), 1000)
log.warning(str(e))
level = self.scalar_data.loc[subj, self.nominal_name]
```

---

## GUIs generados (archivos `qt_guis/`)

Los archivos de interfaz generados por `pyuic5` (`anova.py`, `linear_reg.py`, `sample_overview.py`, `correlations.py`) ya habían sido migrados en semanas anteriores. La verificación confirmó que todos importan únicamente `PyQt5`:

| Archivo GUI | Estado |
|---|---|
| `qt_guis/anova.py` | PyQt5 ✓ |
| `qt_guis/linear_reg.py` | PyQt5 ✓ |
| `qt_guis/correlations.py` | PyQt5 ✓ |
| `qt_guis/sample_overview.py` | PyQt5 ✓ |
| `qt_guis/parallel_coordinates.py` | PyQt5 + QWebEngineView ✓ |

---

## Dependencias externas requeridas

### rpy2 — Puente Python ↔ R

Los módulos `anova_task.py` y `lm_task.py` requieren `rpy2` para ejecutar análisis estadísticos en R. El paquete fue instalado correctamente:

```
pip install rpy2==3.6.7
```

Sin embargo, `rpy2` también requiere que **R esté instalado en el sistema** y que la variable de entorno `R_HOME` apunte al directorio de instalación de R. Sin R, el módulo lanza:

```
ModuleNotFoundError / ValueError: Unable to determine R home
```

**Para habilitar ANOVA y Modelo Lineal**, es necesario:
1. Instalar R desde [https://cran.r-project.org/bin/windows/base/](https://cran.r-project.org/bin/windows/base/)
2. Verificar con: `py -3.13 -c "import rpy2.robjects; print('OK')"`

Los módulos `correlations.py`, `sample_overview.py`, `parallel_coordinates_app.py` y `export_vars.py` **no dependen de R** y funcionan sin él.

---

## Resumen de cambios por archivo

| Archivo | PyQt4→5 | e.message | get_values | .ix[] | Otros |
|---|---|---|---|---|---|
| `export_vars.py` | ✓ | — | — | — | — |
| `parallel_coordinates_app.py` | ✓ | — | — | — | — |
| `qt_guis/parallel_coordinates.py` | ✓ | — | — | — | QWebKit→QWebEngine |
| `anova_task.py` | ✓ | ✓ (×1) | ✓ (×5) | — | — |
| `lm_task.py` | ✓ | ✓ (×1) | ✓ (×2) | — | — |
| `correlations.py` | ✓ | — | ✓ (×3) | — | Qt4Agg→Qt5Agg, corrplot→heatmap, color_cycle→prop_cycle, regplot API, linregress API, plt→Figure, bounds check |
| `sample_overview.py` | ✓ | ✓ (×14) | — | ✓ (×5) | — |

---

## Estado final de los módulos

| Módulo | Sintaxis | Importación PyQt5 | Ejecución | Observaciones |
|---|---|---|---|---|
| `export_vars.py` | ✓ | ✓ | ✓ | Funcional |
| `parallel_coordinates_app.py` | ✓ | ✓ | ✓ | Requiere servidor Tornado activo |
| `anova_task.py` | ✓ | ✓ | Pendiente | Requiere R instalado |
| `lm_task.py` | ✓ | ✓ | Pendiente | Requiere R instalado |
| `correlations.py` | ✓ | ✓ | ✓ | Validado con runtime |
| `sample_overview.py` | ✓ | ✓ | Por validar | Módulo extenso (~1180 líneas) |

---

## Lecciones técnicas

1. **Figuras matplotlib embebidas en Qt** no deben usarse con la API global `plt.*`. La figura debe crearse con `matplotlib.figure.Figure` directamente y todos los métodos de dibujo deben llamarse sobre `self.f` y `self.ax`.

2. **`sns.corrplot` fue eliminado** en seaborn 0.12 sin deprecation warning previo. La alternativa correcta es `sns.heatmap` con una máscara triangular.

3. **`scipy.stats.linregress`** ya no acepta una matriz 2D; requiere `x` e `y` como argumentos separados.

4. **`QtWebKit`** fue eliminado completamente de PyQt5. Toda visualización web debe migrarse a `QtWebEngineWidgets.QWebEngineView`.

5. **`axes.color_cycle`** (matplotlib 1.x) fue reemplazado por `axes.prop_cycle` en matplotlib 2.0+.

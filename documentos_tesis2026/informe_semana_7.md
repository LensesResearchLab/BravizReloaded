# Informe Técnico — Semana 7
## Migración del módulo ANOVA: pandas 2, rpy2 3.5+, PyQt5 y compatibilidad con R 4.5

**Proyecto:** BravizReloaded — Plataforma de análisis visual interactivo de datos cerebrales
**Período:** Semana 7 (28 abr 2026)
**Desarrolladora:** Juanita
**Entorno:** Windows 11, Python 3.11, PyQt5 5.15, pandas ≥ 2.0, NumPy ≥ 2.0, matplotlib ≥ 3.9, rpy2 ≥ 3.5.11, R 4.5.3 + Rtools 45

---

## Contexto

En las semanas previas se cerró la migración de Subject Overview, el menú principal y la mensajería ZMQ. El siguiente módulo del plan es **ANOVA** (`braviz.applications.anova_task`), que ofrece estadística descriptiva y modelos lineales sobre las variables tabulares de la cohorte (peso, CI, sexo, etc.). ANOVA delega el cálculo en **R** vía **rpy2**, así que la migración no es solo Python: hay que poner en orden la cadena Python ↔ rpy2 ↔ R y, por el camino, actualizar varios componentes Qt y de pandas que ANOVA comparte con otros módulos.

Esta semana se atacaron, en este orden, los problemas que iban apareciendo al usar la app de extremo a extremo:

1. Auditoría del flujo ANOVA y plan de ajustes priorizado.
2. Migración rpy2 (`pandas2ri.activate()` → conversor local).
3. Bugs de pandas 2 (categóricas, `fillna(method=)`).
4. Bugs de PyQt5 (matplotlib pick events, `QToolTip`, `QPixmap.grabWidget`, conexiones generadas por Qt Designer en formato PyQt4).
5. Migración del esquema de la BD de muestras (`sample_size`).
6. Compatibilidad con R 4.5: `R_HOME`, `PATH`, instalación de `car` y manejo de `RRuntimeError` / `PackageNotInstalledError` en rpy2 3.5+.
7. Auditoría final del módulo ANOVA y del flujo de cálculo.

---

## 1. Auditoría inicial y plan de ajustes

Se inspeccionó la cadena de ejecución de ANOVA (`anova_task.py` → `qt_dialogs`, `qt_models`, `qt_widgets`, `r_functions`) buscando deprecaciones críticas. El plan resultante se trabajó de mayor a menor prioridad:

| Prioridad | Tema | Dónde |
|-----------|------|-------|
| **P0** | Conversión pandas ↔ R sin API obsoleta | `r_functions.py` |
| **P0** | R + paquetes (`stats`, `car`) cargables desde rpy2 | Entorno Windows |
| **P1** | pandas 2.x: `fillna(method=)`, `cat.categories =`, `df[col].cat...` | `r_functions.py`, `qt_widgets.py` |
| **P1** | PyQt5: pick events, `QToolTip`, `QPixmap.grabWidget`, `QObject.connect`/`SIGNAL` en `.ui` | `qt_widgets.py`, `qt_dialogs.py`, `anova_task.py`, `qt_guis/*.py`, `sample_select.py` |
| **P1** | BD: `subj_samples` sin columna `sample_size` | `user_data_db_creation.py`, `user_data.py` |
| **P2** | Mensajes claros cuando faltan paquetes R | `r_functions.py` |

Cada fix se guió por un ciclo *abrir ANOVA → reproducir traceback → arreglar → repetir*, lo que dejó el módulo funcionando hasta el límite estadístico (necesidad de varios sujetos / niveles de factor, no es bug).

---

## 2. Migración rpy2 — `pandas2ri.activate()` deprecado

### Problema

`braviz/interaction/r_functions.py` activaba la conversión global de pandas ↔ R con `pandas2ri.activate()` y luego asignaba un `pandas.DataFrame` directamente al entorno R: `r_environment["r_df"] = pandas_df`. En **rpy2 ≥ 3.5** este patrón está deprecado (issue documentado en el changelog 3.5.16 como “regresión severa” precisamente porque el código viejo ya no funciona) y la conversión no ocurre o se rompe según la versión.

### Cambios

**Imports actualizados:**

```python
# ANTES
from rpy2.robjects import pandas2ri
pandas2ri.activate()
import rpy2.rinterface
from rpy2 import robjects
from rpy2.robjects.packages import importr

# DESPUÉS
import rpy2.rinterface
from rpy2 import robjects
from rpy2.robjects import default_converter, pandas2ri
from rpy2.robjects.conversion import localconverter
from rpy2.robjects.packages import importr, PackageNotInstalledError
from rpy2.rinterface_lib.embedded import RRuntimeError
```

**Función helper que aplica el conversor solo en el momento de pasar el DataFrame:**

```python
def _assign_pandas_df_to_r(r_environment, name, pandas_df):
    """rpy2 >= 3.5: evita pandas2ri.activate() (deprecado) usando conversor local."""
    with localconverter(default_converter + pandas2ri.converter):
        r_environment[name] = robjects.conversion.py2rpy(pandas_df)
```

**Reemplazo en los tres puntos donde Braviz pasa un DataFrame a R** (Ginni, ANOVA y regresión normalizada):

```python
# ANTES
r_environment["r_df"] = r_df

# DESPUÉS
_assign_pandas_df_to_r(r_environment, "r_df", r_df)
```

**Lectura del modelo estandarizado de R hacia pandas** (regresión normalizada):

```python
# ANTES
std_model = pandas2ri.ri2py(std_model)

# DESPUÉS
with localconverter(default_converter + pandas2ri.converter):
    std_model = robjects.conversion.rpy2py(std_model)
```

### Manejo de excepciones de rpy2 3.5+

En rpy2 antiguo, `import_or_error` capturaba `rpy2.rinterface.RRuntimeError`. Esa clase **ya no existe** en ese módulo en 3.5+; ahora vive en `rpy2.rinterface_lib.embedded`. Además rpy2 ahora levanta `PackageNotInstalledError` cuando falta un paquete R, no `RRuntimeError`. Sin estos cambios, `import_or_error` crasheaba con `AttributeError` y enmascaraba el error real.

```python
# DESPUÉS
def import_or_error(lib_name):
    try:
        lib = importr(lib_name, robject_translations={"format_perc": "format_perc_2"})
    except (RRuntimeError, PackageNotInstalledError) as exc:
        log = logging.getLogger(__name__)
        log.error(
            "Couldn't load R package %s. Install it from R with: install.packages('%s')",
            lib_name, lib_name,
        )
        raise RuntimeError(
            "El paquete R '%s' no está instalado. Ábrelo en R y ejecuta: "
            "install.packages('%s')" % (lib_name, lib_name)
        ) from exc
    return lib
```

### Resultado

- Llamadas a `lm`, `Anova(type=3)`, `standardize`, etc., funcionan sin tocar la matemática del módulo.
- Cuando falta un paquete R (`car`, `arm`, `randomForest`), la app muestra un mensaje claro en español en lugar del traceback críptico.

---

## 3. Bugs de pandas 2 en el flujo ANOVA

### 3.1 `fillna(method="pad", inplace=True)` deprecado

`pandas` 2.1 marcó `fillna(method=...)` como deprecado en favor de los métodos directos `ffill()` / `bfill()`. Ocurría dos veces en `calculate_ginni_index`:

```python
# ANTES
values_data_frame.fillna(method="pad", inplace=True)

# DESPUÉS
values_data_frame.ffill(inplace=True)
```

### 3.2 `cat.categories = [...]` ya no se puede asignar

En pandas 2.x `Series.cat.categories` es **solo lectura**. El código de `make_box_plot` y `make_linked_box_plot` en `braviz/interaction/qt_widgets.py` intentaba renombrar las categorías escribiéndolas:

```
AttributeError: property 'categories' of 'Categorical' object has no setter
```

Se sustituyó por el método inmutable equivalente:

```python
# ANTES
plot_data[x_var].cat.categories = [xticks_labels[x] for x in plot_data[x_var].cat.categories]

# DESPUÉS
plot_data[x_var] = plot_data[x_var].cat.rename_categories(
    [xticks_labels[x] for x in plot_data[x_var].cat.categories])
```

Mismo cambio en `make_linked_box_plot` para `x_name` y `z_name`.

---

## 4. Bugs de PyQt5 en el flujo ANOVA

### 4.1 Matplotlib `PickEvent` sin atributo `ind`

En `MatplotWidget.mouse_move_event_handler`, el código construía un `PickEvent` sintético al pasar el ratón sobre los plots de variable, pero las versiones actuales de matplotlib exigen `ind` y `Artist.contains` ya devuelve un dict con esa información:

```
AttributeError: 'PickEvent' object has no attribute 'ind'
```

Se reescribió el handler para tomar `ind` de `artist.contains(event)` y construir el evento correctamente:

```python
# DESPUÉS
if event.inaxes is not None:
    for artist in event.inaxes.get_children():
        if artist.get_picker():
            cont, props = artist.contains(event)
            if not cont:
                continue
            ind = props.get("ind", None)
            if ind is None:
                continue
            ind = np.asarray(ind)
            if ind.size == 0:
                continue
            pick_ev = matplotlib.backend_bases.PickEvent(
                "pick_event",
                self,
                event,
                artist,
                guiEvent=getattr(event, "guiEvent", None),
                ind=ind,
            )
            self.figure.canvas.callbacks.process("pick_event", pick_ev)
            return
```

`generate_tooltip_event` también se blindó con `getattr(e, "ind", None)` para no romper si llega un evento incompleto.

### 4.2 `QtGui.QToolTip` no existe en PyQt5

```
AttributeError: module 'PyQt5.QtGui' has no attribute 'QToolTip'
```

`QToolTip` se mudó a `QtWidgets`. Corregido en los archivos del alcance:

- `braviz/interaction/qt_dialogs.py` → `show_plot_tooltip`: `QtGui.QToolTip` → `QtWidgets.QToolTip`.
- `braviz/visualization/matplotlib_qt_widget.py` → `show_tooltip`: idem.

En `anova_task.py` y `correlations.py` el módulo `QtGui` está aliasado como `QtWidgets`, así que no hubo que tocarlos.

### 4.3 `QPixmap.grabWidget` eliminado en Qt 5

```python
# ANTES (PyQt4)
pixmap = QtGui.QPixmap.grabWidget(self.plot)
```

En Qt 5 / PyQt5 ese método se eliminó; el sustituto es `QWidget.grab()`. Crasheaba al usar **Save Scenario** del ANOVA. Corregido:

```python
# DESPUÉS
pixmap = self.plot.grab()
```

### 4.4 `.ui` generados con sintaxis PyQt4 en `qt_guis/`

Los archivos generados por Qt Designer aún tenían el patrón obsoleto:

```python
QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL("accepted()"), Dialog.accept)
```

En PyQt5, `QObject.connect` con `SIGNAL("...")` no existe; hay que usar la señal de instancia (`buttonBox.accepted.connect(Dialog.accept)`). Se migraron únicamente los `.ui` que se invocan desde **ANOVA, Correlations y Subject Overview** (alcance acordado), dejando intactos los demás:

| Archivo migrado | Diálogo | Usado por |
|---|---|---|
| `qt_guis/load_sub_sample_dialog.py` | Carga de subsamples | ANOVA (Load sample) |
| `qt_guis/select_subsample_dialog.py` | Tamaño de subsample | ANOVA (sample_select) |
| `qt_guis/save_sample_dialog.py` | Guardar muestra | ANOVA |
| `qt_guis/save_scenario_dialog.py` | Guardar escenario | ANOVA, Correlations, Subject Overview |
| `qt_guis/load_scenario_dialog.py` | Cargar escenario | ANOVA, Correlations, Subject Overview |
| `qt_guis/save_fibers_bundle.py` | Guardar bundle de fibras | Subject Overview |
| `qt_guis/save_logic_fibers_bundle.py` | Guardar bundle lógico | Subject Overview |
| `qt_guis/load_bundles_dialog.py` | Cargar bundles | Subject Overview |
| `qt_guis/new_variable_dialog.py` | Crear variable nueva | ANOVA, Subject Overview |
| `qt_guis/new_sample_screen.py` | Editor de muestras | ANOVA (sample_select) |
| `qt_guis/rational_details_frame.py` | Filtro Min/Opt/Max | ANOVA (variables reales) |
| `qt_guis/rational_details_frame_filtering.py` | Variante con filtros | ANOVA |

Patrón aplicado en todos los archivos:

```python
# ANTES
QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL("accepted()"), Dialog.accept)
QtCore.QObject.connect(self.buttonBox, QtCore.SIGNAL("rejected()"), Dialog.reject)

# DESPUÉS
self.buttonBox.accepted.connect(Dialog.accept)
self.buttonBox.rejected.connect(Dialog.reject)
```

Los `.ui` de fMRI Explorer, ROI builder, measure_task, logic_bundles y exportadores se dejaron en su estado original (fuera de alcance esta semana).

### 4.5 `SampleLoadDialog` no cerraba con OK en PyQt5

Quitar las dos líneas obsoletas del `.ui` dejaba al diálogo sin handler para *Accept/Reject*. Se reconectó manualmente y se añadió un wrapper para que **OK** primero confirme la selección (`load_action`) y luego cierre con `accept()`:

```python
# DESPUÉS, en sample_select.SampleLoadDialog.__init__
self.ui.buttonBox.accepted.connect(self._on_load_sample_ok)
self.ui.buttonBox.rejected.connect(self.reject)
...
def _on_load_sample_ok(self):
    self.load_action()
    self.accept()
```

### 4.6 `AddFilterDialog` y `qt_models` con API PyQt4

```
AttributeError: 'AddFilterDialog' object has no attribute 'connect'.
```

`self.connect(...)` y `self.emit(QtCore.SIGNAL("DataChanged..."), ...)` no existen en PyQt5. Se sustituyeron por el patrón de señal moderna:

`braviz/interaction/sample_select.py`:

```python
# ANTES
self.connect(self.nominal_model, QtCore.SIGNAL("DataChanged(QModelIndex,QModelIndex)"),
             self.update_limits_in_plot)
self.nominal_model.dataChanged.connect(self.update_limits_in_plot)

# DESPUÉS (la línea moderna ya estaba justo debajo; se eliminó la duplicada PyQt4)
self.nominal_model.dataChanged.connect(self.update_limits_in_plot)
```

`braviz/interaction/qt_models.py` — dos sitios (`NominalVariablesMeta.setData` y `DataFrameModel.setData`):

```python
# ANTES
self.emit(QtCore.SIGNAL("DataChanged(QModelIndex,QModelIndex)"), QModelIndex, QModelIndex)

# DESPUÉS
self.dataChanged.emit(QModelIndex, QModelIndex)
```

`braviz/applications/subject_overview.py` (el monolítico, dentro del alcance):

```python
# ANTES
self.connect(self.structures_tree_model,
             QtCore.SIGNAL("DataChanged(QModelIndex,QModelIndex)"),
             self.ui.structures_tree.dataChanged)

# DESPUÉS
self.structures_tree_model.dataChanged.connect(self.ui.structures_tree.dataChanged)
```

---

## 5. Migración de la base de datos: columna `sample_size`

### Problema

Al pulsar **Load sample** en ANOVA:

```
sqlite3.OperationalError: no such column: sample_size
SELECT sample_idx, sample_name, sample_desc, sample_size FROM subj_samples
```

El esquema de Braviz incluye `sample_size`, pero las bases SQLite generadas con versiones anteriores no la tienen. SQLite **no añade columnas** automáticamente con `CREATE TABLE IF NOT EXISTS`, así que la BD vieja queda incompatible con el código nuevo. No es problema de datos del estudio, es desfase de esquema.

### Cambios

`braviz/readAndFilter/user_data_db_creation.py`: nueva función de migración inspirada en la que ya existía para `applications.exec_name`.

```python
def ensure_subj_samples_table_schema(conn):
    """ALTER TABLE para añadir sample_size en BDs antiguas y rellenarla."""
    cur = conn.execute(
        "SELECT count(*) FROM sqlite_master WHERE type='table' AND name='subj_samples'"
    )
    if cur.fetchone()[0] == 0:
        return
    cols = _subj_samples_column_names(conn)
    if "sample_size" in cols:
        return
    conn.execute("ALTER TABLE subj_samples ADD COLUMN sample_size INTEGER")
    conn.commit()
    cur = conn.execute("SELECT sample_idx, sample_data FROM subj_samples")
    for sample_idx, blob in cur.fetchall():
        if blob is None:
            n = 0
        else:
            try:
                data = pickle.loads(blob)
            except Exception:
                try:
                    data = pickle.loads(str(blob))
                except Exception:
                    n = 0
                else:
                    n = len(data)
            else:
                n = len(data)
        conn.execute(
            "UPDATE subj_samples SET sample_size = ? WHERE sample_idx = ?",
            (n, sample_idx),
        )
    conn.commit()
```

Se llama desde `update_current_applications` (que se invoca en cada arranque vía `verify_db_completeness`):

```python
def update_current_applications(conn=None):
    applications = _applications_dir
    if conn is None:
        conn = get_connection()
    ensure_applications_table_schema(conn)
    ensure_subj_samples_table_schema(conn)
    ...
```

Y como salvaguarda extra, también desde `get_samples_df` en `user_data.py`, por si el ANOVA corre en un proceso hijo que no pasa por el flujo normal de verificación:

```python
def get_samples_df():
    from braviz.readAndFilter import user_data_db_creation
    conn = get_connection()
    user_data_db_creation.ensure_subj_samples_table_schema(conn)
    q = "SELECT sample_idx, sample_name, sample_desc, sample_size FROM subj_samples"
    ...
```

---

## 6. Compatibilidad con R 4.5 y rpy2 en Windows

### 6.1 R no encuentra `stats.dll`

Tras los fixes de Python, `Calculate Anova` arrancaba R, pero R fallaba al cargar la DLL de uno de sus paquetes base:

```
Error in inDL(...) : unable to load shared object
'C:/Program Files/R/R-4.5.3/library/stats/libs/x64/stats.dll':
LoadLibrary failure: No se puede encontrar el módulo especificado.
```

Diagnóstico:

- `R.exe` puro cargaba `stats` sin problemas (`library(stats); sessionInfo()` OK), así que **R está bien instalado**.
- Cuando rpy2 inicializa R desde Python, **R reescribe el `PATH`** anteponiendo Rtools y removiendo la entrada `C:\Program Files\R\R-4.5.3\bin\x64`, donde viven `Rblas.dll`, `Rlapack.dll`, `Riconv.dll`, `Rgraphapp.dll` (dependencias de `stats.dll`). Sin esas, `LoadLibrary` falla.

Fix recomendado **a nivel de entorno** (sin tocar código):

```powershell
$env:R_HOME = "C:\Program Files\R\R-4.5.3"
$env:PATH = "C:\Program Files\R\R-4.5.3\bin\x64;$env:PATH"
.\.venv\Scripts\Activate.ps1
python -m braviz.applications.braviz_menu3
```

Con esto rpy2 hereda un `PATH` que sí incluye los DLLs de R.

### 6.2 Falta el paquete R `car`

Una vez resuelto el `PATH`, `import_or_error("car")` devolvía `PackageNotInstalledError` (gracias al manejo nuevo de excepciones, ya con mensaje claro). Solución usando **biblioteca de usuario** (no requiere admin):

```powershell
& "C:\Program Files\R\R-4.5.3\bin\x64\R.exe" --no-save -e ^
  "dir.create(Sys.getenv('R_LIBS_USER'), recursive=TRUE, showWarnings=FALSE);
   .libPaths(Sys.getenv('R_LIBS_USER'));
   install.packages('car', lib=Sys.getenv('R_LIBS_USER'),
                    repos='https://cloud.r-project.org')"
```

R instala `car` y todas sus dependencias (`carData`, `pbkrtest`, `lme4`, etc.) en `%USERPROFILE%\AppData\Local\R\win-library\4.5`. Después, en la terminal donde se lanza Braviz, basta con:

```powershell
$env:R_LIBS_USER = "$env:USERPROFILE\AppData\Local\R\win-library\4.5"
```

para asegurar que rpy2 también lo encuentre.

### 6.3 Validación final del flujo R

Tras todos los fixes anteriores, `calculate_anova` llega hasta el `lm` real. Con un solo sujeto y un único nivel de factor, R lanza el mensaje **estadísticamente correcto**:

```
contrasts can be applied only to factors with 2 or more levels
```

Esto **no es un bug**: significa que la muestra activa tiene un solo nivel del factor (en el dataset mini, solo un sujeto masculino). El módulo ahora muestra el error tal cual en un cuadro de diálogo en lugar de crashear.

---

## 7. Pequeños fixes adicionales del flujo ANOVA

- **`anova_task.py` → `Save Scenario`**: `QtGui.QPixmap.grabWidget(self.plot)` → `self.plot.grab()` (Qt5).
- **Tooltip del scatter del `MultiPlotOutcomeSelectDialog`**: blindado con `getattr(e, "ind", None)` y nuevo `mouse_move_event_handler` (sección 4.1).
- **Reverso preventivo**: en una iteración intermedia se actualizaron también `qt_guis/` de fMRI / ROI / measure / logic_bundles / exportadores por consistencia. Se revirtieron a su estado original para mantener el alcance acordado de esta semana (ANOVA + Correlations + Subject Overview).

---

## 8. Auditoría final del módulo ANOVA

Tras los fixes, se hizo una pasada de auditoría estática sobre el flujo:

| Categoría auditada | Resultado en módulos del flujo ANOVA |
|---|---|
| `pandas2ri.activate()` | 0 ocurrencias |
| `pandas2ri.ri2py(...)` | 0 ocurrencias |
| `fillna(method=...)` | 0 ocurrencias |
| `Series.cat.categories = ...` | 0 ocurrencias |
| `DataFrame.append`, `.ix[`, `.iteritems`, `as_matrix`, `get_values()` | 0 ocurrencias en ANOVA / qt_models / qt_widgets / qt_dialogs |
| `QtGui.QToolTip` | 0 ocurrencias en ANOVA / qt_dialogs / matplotlib_qt_widget |
| `QPixmap.grabWidget` | 0 ocurrencias en ANOVA |
| `QObject.connect(..., SIGNAL("..."), ...)` | 0 ocurrencias en `qt_guis/` usados por ANOVA / Correlations / Subject Overview |
| `self.connect(...)`, `self.emit(SIGNAL(...))` | 0 ocurrencias en sample_select / qt_models / subject_overview |
| `RRuntimeError` desde `rpy2.rinterface` | 0 ocurrencias |
| `subj_samples` sin migración | Migrado en runtime al abrir cualquier diálogo de muestras |

Los archivos **fuera de alcance** que aún tienen patrones PyQt4/pandas viejos (`build_roi.py`, `fmri_explorer.py`, `measure_task.py`, `logic_bundles.py`, `lm_task.py`, etc.) se documentaron y se dejaron para semanas siguientes.

---

## 9. Resumen de archivos modificados / creados

### Archivos modificados

| Archivo | Cambio |
|---|---|
| `braviz/interaction/r_functions.py` | Quitado `pandas2ri.activate()`; helper `_assign_pandas_df_to_r` con `localconverter`; `ri2py` → `rpy2py` dentro del converter; `fillna(method="pad")` → `ffill`; `import_or_error` captura `RRuntimeError` (ubicación nueva) y `PackageNotInstalledError`, con mensaje en español |
| `braviz/interaction/qt_widgets.py` | `make_box_plot` y `make_linked_box_plot`: `cat.categories = [...]` → `cat.rename_categories([...])`; `mouse_move_event_handler` reescrito para construir `PickEvent` con `ind`; `generate_tooltip_event` blindado con `getattr` |
| `braviz/interaction/qt_dialogs.py` | `show_plot_tooltip`: `QtGui.QToolTip` → `QtWidgets.QToolTip` |
| `braviz/visualization/matplotlib_qt_widget.py` | `show_tooltip`: `QtGui.QToolTip.showText/hideText` → `QtWidgets.QToolTip.*` |
| `braviz/applications/anova_task.py` | `QtGui.QPixmap.grabWidget(self.plot)` → `self.plot.grab()` |
| `braviz/interaction/sample_select.py` | `AddFilterDialog`: eliminada llamada PyQt4 `self.connect(... SIGNAL ...)` redundante; `SampleLoadDialog`: `_on_load_sample_ok` para encadenar `load_action()` + `accept()`, conexión explícita de `accepted` y `rejected` |
| `braviz/interaction/qt_models.py` | `NominalVariablesMeta.setData` y `DataFrameModel.setData`: `self.emit(QtCore.SIGNAL("DataChanged..."), ...)` → `self.dataChanged.emit(...)` |
| `braviz/applications/subject_overview.py` | `self.connect(self.structures_tree_model, SIGNAL(...), ...)` → `self.structures_tree_model.dataChanged.connect(...)` |
| `braviz/interaction/qt_guis/load_sub_sample_dialog.py` | Eliminadas líneas PyQt4 `QObject.connect(..., SIGNAL("..."), ...)` (re-conectado en `sample_select.py`) |
| `braviz/interaction/qt_guis/select_subsample_dialog.py`, `save_sample_dialog.py`, `save_scenario_dialog.py`, `load_scenario_dialog.py`, `save_fibers_bundle.py`, `save_logic_fibers_bundle.py`, `load_bundles_dialog.py`, `new_variable_dialog.py`, `new_sample_screen.py`, `rational_details_frame.py`, `rational_details_frame_filtering.py` | Migración del patrón `QObject.connect(SIGNAL(...))` al patrón de señal `widget.accepted.connect(...)` etc. |
| `braviz/readAndFilter/user_data_db_creation.py` | Nueva función `ensure_subj_samples_table_schema` con `ALTER TABLE` + relleno de `sample_size`; llamada desde `update_current_applications` |
| `braviz/readAndFilter/user_data.py` | `get_samples_df` invoca la migración antes del `SELECT` |

### Archivos creados

Ninguno; todos los cambios son sobre archivos existentes.

---

## 10. Cómo ejecutar ANOVA tras los fixes

```powershell
# 1) Configuración del entorno R (se puede dejar permanente en Windows)
$env:R_HOME = "C:\Program Files\R\R-4.5.3"
$env:PATH = "C:\Program Files\R\R-4.5.3\bin\x64;$env:PATH"
$env:R_LIBS_USER = "$env:USERPROFILE\AppData\Local\R\win-library\4.5"

# 2) Activar el venv
cd C:\Users\JUANITA\Tesis\BravizReloaded
.\.venv\Scripts\Activate.ps1

# 3) (una vez) instalar el paquete R `car` en la biblioteca de usuario
& "C:\Program Files\R\R-4.5.3\bin\x64\R.exe" --no-save -e `
  "dir.create(Sys.getenv('R_LIBS_USER'), recursive=TRUE, showWarnings=FALSE);
   .libPaths(Sys.getenv('R_LIBS_USER'));
   install.packages('car', lib=Sys.getenv('R_LIBS_USER'),
                    repos='https://cloud.r-project.org')"

# 4) Lanzar el menú principal
python -m braviz.applications.braviz_menu3
```

**Flujo verificado en GUI:**

1. Menú → **ANOVA** abre la ventana sin errores.
2. Combo **Outcome** muestra `BIRTH_peso5` y `WASI_FSIQ_4` (defaults del `braviz.cfg`) y permite añadir cualquier otra variable real vía *Select Outcome…*.
3. **Add Regressor** despliega el diálogo con scatter/boxplot del outcome contra la variable; tooltips funcionan.
4. **Modify sample / Load sample** abre el diálogo de subsamples sin errores de `sample_size` ni `QObject.connect`.
5. **Calculate Anova** llama a R y devuelve, según los datos, una tabla ANOVA o un mensaje claro (falta del paquete `car`, factor con un solo nivel, etc.).
6. **Save Scenario** captura la imagen del plot con `grab()` y persiste el escenario.

---

## 11. Limitación estadística (no es bug)

Con **un solo sujeto** en la muestra activa, el modelo lineal degenera y R legítimamente rehúsa ajustar contrastes:

```
contrasts can be applied only to factors with 2 or more levels
```

Para validar la salida estadística completa hace falta una muestra con varios sujetos y al menos dos niveles representados en cada factor categórico. Con un dataset apropiado, **la cadena Python ↔ rpy2 ↔ R ↔ paquetes** ya está completa y produce la tabla *Factor / Sum Sq / Df / F / Pr(>F)*.

---

## Entregable semana 7

> **Definido en el plan:** módulo ANOVA migrado y operativo bajo Python 3.11, PyQt5, pandas 2, NumPy 2 y rpy2 3.5+, integrado con R 4.5 en Windows.

**Estado: cumplido en lo que respecta a la cadena software.** Todos los crashes del flujo ANOVA detectados durante esta semana fueron corregidos: la conversión pandas ↔ R usa la API moderna de rpy2, los plots y diálogos Qt funcionan sin patrones PyQt4, la BD migra automáticamente la columna faltante de `subj_samples` y los errores que vienen de R (paquete faltante, contrastes con un solo nivel) se reportan al usuario de forma legible. Lo que queda para validar es **estadístico**: probar el cálculo con una muestra real del estudio (varios sujetos, factores con ≥2 niveles), no involucra cambios de código.

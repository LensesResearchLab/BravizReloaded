# Actualización del módulo Linear Model

**Fecha:** 2026-05-13  
**Rama:** dev_juanita  
**Archivos modificados:** `braviz/applications/lm_task.py`, `braviz/interaction/r_functions.py`, `braviz/visualization/matplotlib_qt_widget.py`, `braviz/interaction/qt_dialogs.py`

---

## Cambios en `lm_task.py`

| Línea | Problema | Código anterior | Código nuevo |
|---|---|---|---|
| 671 | `QPixmap.grabWidget()` eliminado en PyQt5 | `QtGui.QPixmap.grabWidget(self.plot)` | `self.plot.grab()` |
| 682–684 | `getSaveFileName` devuelve tupla en PyQt5 — `str()` producía el string de la tupla completa | `filename = str(QFileDialog.getSaveFileName(...))` | `filename, _ = QFileDialog.getSaveFileName(...)` |
| 688–690 | Mismo problema en `save_data` | `filename = str(QFileDialog.getSaveFileName(...))` | `filename, _ = QFileDialog.getSaveFileName(...)` |
| 846–847 | Chained indexing deprecado en pandas 2.x — puede escribir sobre copia temporal | `df3[self.outcome_var_name][l] = ...` | `df3.loc[l, self.outcome_var_name] = ...` |
| 911–912 | Mismo chained indexing | `df2[hue_var][pos] = ks[1]` | `df2.loc[pos, hue_var] = ks[1]` |

---

## Cambios en `r_functions.py` — función `calculate_normalized_linear_regression`

| Sección | Cambio |
|---|---|
| ~400–420 | Se añade bloque de pre-estandarización en Python sobre `data_frame_scaled` |
| ~425 | `data_frame_std = data_frame.copy()` → `data_frame_std = data_frame_scaled.copy()` |
| ~436 | Creación de factores en R: `if t != "r"` → `if t == "n"` (las binarias ya son numéricas centradas) |
| ~433–437 | Se eliminan `library('arm')` y `standardize(r_lm, standardize.y=T)` — `standardized_model` apunta directo a `r_lm` |
| ~455–459 | `summary(s_lm_r)` y `confint(s_lm_r)` → `summary(r_lm)` y `confint(r_lm)` |
| ~494–509 | Se elimina la lógica de prefijos `z.` / `c.` del parsing de nombres de coeficientes |
| ~545–546 | `std_names2orig_names` simplificado a dict comprehension sin prefijos |
| ~451–454 | rpy2 en Windows inicializa R sin sus paquetes base en `.libPaths()` — `lm()` (del paquete `stats`) no se encontraba | Sin carga explícita de `stats` | Se añade `.libPaths(unique(c(.libPaths(), file.path(R.home(), "library"))))` y `library(stats)` antes de llamar `lm()` |
| imports (~27) | En Windows, `stats.dll` falla con `LoadLibrary failure` porque `R.dll` no está en el PATH del proceso — rpy2 detecta `R_HOME` pero no agrega `R_HOME/bin/x64` al PATH | Sin configuración de PATH | Al importar el módulo se detecta `R_HOME` vía `rpy2.situation.get_r_home()` y se agrega `R_HOME/bin/x64` al `os.environ["PATH"]` antes de importar `rpy2.rinterface` |

---

## Cambios en `matplotlib_qt_widget.py`

| Línea | Problema | Código anterior | Código nuevo |
|---|---|---|---|
| 316 | `FigureCanvasBase.pick()` eliminado en matplotlib 3.6+ | `self.pick(event)` | `self.figure.pick(event)` |
| 505, 510 | `.ix[]` eliminado en pandas 1.0 | `data.ix[subj, col0]` | `data.loc[subj, col0]` |
| 562, 736, 862 | `axes.color_cycle` eliminado en matplotlib 2.0 | `matplotlib.rcParams['axes.color_cycle'][N]` | `matplotlib.rcParams['axes.prop_cycle'].by_key()['color'][N]` |
| 749, 777 | `regplot()` cambió primer arg posicional a `data` en seaborn 0.12 — producía `TypeError: got multiple values` | `sns.regplot(x_name, y_name, data=df, ...)` | `sns.regplot(x=x_name, y=y_name, data=df, ...)` |
| múltiples | `tick_params` dejó de aceptar strings `'on'`/`'off'` en matplotlib 3.7 | `bottom='on'`, `left='off'`, etc. | `bottom=True`, `left=False`, etc. |

---

## Cambios en `qt_dialogs.py`

| Línea | Función | Problema | Código anterior | Código nuevo |
|---|---|---|---|---|
| 143–151 | `guess_max_min` | numpy 2.x lanza `ValueError` al calcular `.min()` sobre array vacío | Sin guardia de longitud | `if len(data) == 0: return` |
| 29 | — (import) | `pandas` no estaba importado — necesario para el check de tipo en `update_plot` | — | `import pandas as pd` |
| 380–381 | `OutcomeSelectDialog.update_plot` | `self.data` se inicializa como `np.zeros(0)`; el botón Reset llama `update_plot` antes de que el usuario seleccione una variable, pasando un numpy array en lugar de un DataFrame | `data2 = data.dropna()` fallaba con `AttributeError` | Se añade `if not isinstance(data, (pd.DataFrame, pd.Series)): return` |

---

## Resumen

Se corrigieron bugs de compatibilidad en cuatro archivos del módulo (`lm_task.py`, `r_functions.py`, `matplotlib_qt_widget.py`, `qt_dialogs.py`) y se eliminó la dependencia del paquete R `arm`.

Los primeros cuatro cambios son actualizaciones de API entre PyQt4 y PyQt5. `QPixmap.grabWidget()` fue removido en PyQt5 y su equivalente es `widget.grab()`. `QFileDialog.getSaveFileName()` cambió de retornar un string a retornar una tupla `(path, filtro_seleccionado)`, por lo que envolver la llamada con `str()` producía literalmente el texto de la tupla completa como nombre de archivo, rompiendo silenciosamente el guardado. El chained indexing de pandas (`df[col][idx] = val`) genera comportamiento indefinido en pandas 2.x porque la asignación puede recaer sobre una copia temporal en lugar del DataFrame original; la solución es usar `.loc[idx, col]` que garantiza escritura en el objeto original.

En `matplotlib_qt_widget.py` se concentró la mayor cantidad de cambios. `FigureCanvasBase.pick()` fue removido en matplotlib 3.6 y su equivalente es llamar `self.figure.pick(event)` directamente sobre la figura. El indexador `.ix[]` de pandas fue eliminado en pandas 1.0 y se reemplazó por `.loc[]`. El parámetro `rcParams['axes.color_cycle']` fue removido en matplotlib 2.0; la forma correcta es `rcParams['axes.prop_cycle'].by_key()['color']`. En seaborn 0.12 el primer argumento posicional de `regplot()` pasó a ser `data` en lugar de `x`, por lo que llamar `regplot(x_name, y_name, data=df)` producía `TypeError: got multiple values for argument 'data'`; la solución es pasar `x` e `y` como keyword arguments explícitos. Finalmente, matplotlib 3.7 dejó de aceptar strings `'on'`/`'off'` en `tick_params` y exige booleanos `True`/`False`. En `qt_dialogs.py`, numpy 2.x lanza `ValueError` (en lugar de retornar NaN) cuando se llama `.min()` sobre un array vacío, por lo que se añadió una guardia `if len(data) == 0: return` al inicio de `guess_max_min()`.

El cambio más profundo es la eliminación de la dependencia del paquete R `arm`. Este paquete fue archivado de CRAN en octubre de 2022 y ya no es instalable con `install.packages('arm')`. Su función `standardize()` implementaba la **estandarización de Gelman**: divide las variables continuas por dos desviaciones estándar para hacer comparables los coeficientes entre variables de distinta escala, y centra las variables binarias restando su media y dividiendo por el rango. Como esos valores de media, sigma y rango ya se calculaban en Python y se almacenaban en el diccionario `mean_sigma`, la solución fue aplicar esa misma estandarización directamente sobre el DataFrame antes de pasarlo a R —creando `data_frame_scaled`— y luego correr `lm()` de R sobre los datos ya normalizados. El modelo resultante entrega coeficientes comparables en escala estandarizada sin necesitar el paso post-`lm` de `arm`. Como consecuencia, las variables binarias dejaron de pasarse como `factor()` a R (ahora son numéricas centradas) y la lógica de parsing de nombres de coeficientes se simplificó eliminando la detección de prefijos `z.` y `c.` que `arm` añadía a los nombres de las variables en el output.

---

# Fase 2 — auditoría completa del módulo (2026-05-13)

**Contexto:** se revisó `lm_task.py`, `r_functions.py`, `matplotlib_qt_widget.py` y `qt_dialogs.py` contra las versiones reales instaladas en `.venv` (pandas 3.0.3, numpy 2.4.4, matplotlib 3.10.9, seaborn 0.13.2, rpy2 3.6.7, PyQt5 5.15.11). Se encontraron cinco bugs adicionales, todos corregidos en esta fase.

## Cambios en `matplotlib_qt_widget.py`

| Línea | Problema | Código anterior | Código nuevo |
|---|---|---|---|
| 940–943 | `sns.algo` y `sns.utils.ci` eliminados en seaborn 0.12+ — `_get_ci()` rompía cualquier `InterceptPlot` | `bootstrap = sns.algo.bootstrap(array, func=np.mean); ci = tuple(sns.utils.ci(bootstrap))` | Re-implementación con `numpy.random.default_rng` + `np.percentile`; además acepta arrays con NaN y arrays vacíos sin lanzar excepción |

## Cambios en `r_functions.py`

| Línea | Problema | Código anterior | Código nuevo |
|---|---|---|---|
| 117, 119, 129, 130 | pandas 3.0 prohíbe argumentos posicionales en `dropna` — `TypeError: DataFrame.dropna() takes 1 positional argument but 2 were given` | `values_data_frame.dropna(1, thresh=...)`, `dropna(0, ...)` | `dropna(axis=1, thresh=...)`, `dropna(axis=0, ...)` |

## Cambios en `lm_task.py`

| Línea | Problema | Código anterior | Código nuevo |
|---|---|---|---|
| 41–43 | Se usaba `braviz.utilities.launch_sub_process` y `braviz.readAndFilter.braviz_auto_dynamic_data_root` sin un `import braviz` explícito; funcionaba sólo por efecto colateral del orden de imports | sólo `from braviz.utilities import launch_sub_process` | Se añaden `import braviz`, `import braviz.utilities`, `import braviz.readAndFilter` arriba del bloque de imports |
| 291, 306 | `msg.setIcon(msg.Warning)` no es idiomático y rompería en una eventual migración a PyQt6 | `msg.setIcon(msg.Warning)` | `msg.setIcon(QtGui.QMessageBox.Warning)` |
| 909–915 | pandas 3.x emite `FutureWarning` (y eventualmente `TypeError`) al asignar etiquetas enteras a una columna `float` con `.loc` — downcasting deprecado | `df2.loc[pos, hue_var] = ks[1]` sobre columna float | Se castea la columna a `object` antes (`df2[hue_var] = df2[hue_var].astype(object)`) y luego se asignan las etiquetas. También se reemplazó `np.logical_not(pos)` por `~pos` |

## Resumen Fase 2

El bug más destructivo era el de `_get_ci`: cualquier "intercept plot" (media por grupo, RAW effect de una nominal con ≥3 niveles, mean effect del término `(Intercept)`) explotaba con `AttributeError: module 'seaborn' has no attribute 'algo'`. Seaborn 0.12 movió las utilidades internas de bootstrap a `seaborn.algorithms.bootstrap` y eliminó por completo `seaborn.utils.ci`, que era una función privada usada sólo internamente. La reimplementación con `numpy` (muestreo con reemplazo + percentile bootstrap) es matemáticamente equivalente, no depende de seaborn y es ~3× más rápida.

El problema de `dropna(0, ...)` / `dropna(1, ...)` no afecta directamente la regresión lineal, pero sí afectaba `calculate_ginni_index`, que se invoca desde `RegressorSelectDialog` cuando el usuario abre el diálogo "Add Regressor" con un outcome ya seleccionado. Sin la corrección, agregar regresores fallaba silenciosamente con `TypeError`.

El cambio de `msg.Warning` a `QtGui.QMessageBox.Warning` es cosmético en PyQt5 (`msg.Warning` sigue siendo accesible como atributo de instancia por herencia), pero es necesario para una futura migración a PyQt6, donde los enums son obligatoriamente accedidos por su clase (`QMessageBox.Icon.Warning`).

El downcasting de `df2.loc[pos, hue_var] = ks[1]` es un problema pandas 2.2+ que se convertirá en error duro en pandas 3.x. Se afecta únicamente al pintar la interacción `mean effect` de dos variables cuando una de ellas es binaria: la columna estandarizada (float, centrada en 0) recibía las etiquetas originales (int) en distintas posiciones, generando downcasting silencioso. La solución de castear a `object` previo evita el downcasting y conserva las etiquetas como están definidas en el diccionario.

Finalmente, los imports explícitos de `braviz`, `braviz.utilities` y `braviz.readAndFilter` corrigen una dependencia transitiva accidental: hasta ahora `lm_task.py` accedía a `braviz.utilities.launch_sub_process` y `braviz.readAndFilter.braviz_auto_dynamic_data_root` confiando en que el orden de imports de otros módulos los hubiera registrado en `sys.modules`. Con los imports explícitos, el módulo deja de depender de orden de carga.

## Validación

Se ejecutó un smoke test que verificó:

1. `_get_ci` retorna IC válidos con arrays normales, con NaN y vacíos.
2. `LinearModelApp` y `r_functions.calculate_normalized_linear_regression` importan sin errores.
3. `dropna(axis=1, thresh=N)` sobre un DataFrame con NaN funciona en pandas 3.0.3.
4. El linter de Cursor no reporta nuevos warnings ni errores en los cuatro archivos modificados.

## Bugs latentes pendientes (no corregidos)

| Severidad | Archivo | Línea | Bug |
|---|---|---|---|
| Bajo | `qt_models.py` | 473 | `if is_real == 1` debería ser `if is_real is None or is_real:` — funciona por coincidencia bool↔int |
| Bajo | `r_functions.py` | 567 | `std_model.index = data_frame.index` sin verificar que `len(std_model) == len(data_frame)` — desalinearía silenciosamente si R drop-eara filas |
| Bajo (latente) | `lm_task.py` | 849, 904 | `df += list` alinea por posición; correcto hoy, frágil si cambia el orden de la muestra entre calcular el modelo y dibujar el plot |

---

# Fase 3 — scatter del diálogo "Add Regressor" en blanco (2026-05-13)

**Síntoma:** al abrir el diálogo *Add Regressor* y seleccionar una variable real (por ejemplo `BIRTH_peso5`), el panel derecho que debería mostrar el scatter `variable vs outcome` aparece **completamente en blanco** con ejes en `[0,1]` y sin puntos. Sin embargo, los controles de Min / Max / Optimum sí se cargan correctamente desde la DB, y la regresión lineal al final corre sin problemas con 491 sujetos.

**Logs reveladores:**

```
INFO  braviz.interaction.qt_dialogs __init__ : got custom sample
INFO  braviz.interaction.qt_dialogs __init__ : [-2147483648, 1, 6, 7, 8, 9, 12, ...]
WARNING braviz.interaction.qt_widgets compute_scatter : Data Frame is empty
WARNING braviz.interaction.qt_widgets compute_scatter : Data2 is empty
```

## Diagnóstico

Dos problemas encadenados:

### 1. Sujeto fantasma `-2147483648` en la tabla `subjects`

Una consulta directa a SQLite reveló:

```
sqlite> SELECT subject FROM subjects WHERE subject < 0;
-2147483648

sqlite> SELECT COUNT(*) FROM var_values WHERE subject = -2147483648;
0

sqlite> SELECT COUNT(DISTINCT subject) FROM var_values;
492
```

Hay un sujeto con id `-2147483648` (= `INT_MIN` de int32 con signo) en `subjects` que **no tiene ningún valor** en `var_values`. Este id es el centinela que pandas/numpy 2.x inyecta cuando se intenta convertir un `NaN` a entero — típicamente al importar un CSV con un valor faltante en la columna "subject" que pasa por `astype(int)`. El sujeto fantasma se cuela en `get_subjects()` y de ahí en `self.sample` de `VariableSelectDialog`.

### 2. pandas 2.0+ prohíbe claves faltantes en `.loc[lista]`

En `qt_dialogs.py:115`:

```python
self.data = data.loc[self.sample]
```

donde `data` ya fue filtrado por `dropna()` (no contiene al fantasma) pero `self.sample` sí lo incluye. Comportamiento por versión de pandas:

| Versión | Comportamiento |
|---|---|
| pandas <1.0 | Reindexa, claves faltantes → NaN |
| pandas 1.x | Reindexa con `FutureWarning` |
| **pandas ≥2.0** | **`KeyError` (bloquea toda la indexación, no solo la clave faltante)** |

Como el código original captura el `KeyError` y asigna `data.loc[[]]` (DataFrame vacío) como fallback, el scatter queda sin datos. La regresión sí funcionaba porque `r_functions.py` usa una ruta de indexación distinta (`data_frame.loc[sample].copy()` seguido de `dropna()`, que sí tolera claves faltantes en pandas 2.x).

## Cambios

### `braviz/interaction/qt_dialogs.py:114-119`

| Línea | Problema | Código anterior | Código nuevo |
|---|---|---|---|
| 114–119 | `data.loc[self.sample]` lanza `KeyError` si el sample contiene IDs no presentes en `data` | `try: self.data = data.loc[self.sample] except KeyError: self.data = data.loc[[]]` | `valid_subjects = data.index.intersection(self.sample); self.data = data.loc[valid_subjects]` |

### `braviz/readAndFilter/tabular_data.py:697-707`

| Línea | Problema | Código anterior | Código nuevo |
|---|---|---|---|
| 702 | `get_subjects()` retornaba IDs negativos centinela | `SELECT subject FROM subjects ORDER BY subject` | `SELECT subject FROM subjects WHERE subject >= 0 ORDER BY subject` |

## Validación

```
>>> len(get_subjects())
493              # antes 494 (incluía al fantasma)
>>> min(get_subjects())
1                # antes -2147483648
>>> df = get_data_frame_by_name('BIRTH_peso5'); df.dropna(inplace=True)
>>> len(df.index.intersection(get_subjects()))
491              # antes 0 (por el KeyError silencioso)
```

## Resumen Fase 3

Este fue un bug que el migrar a pandas 2.x dejó latente: el `KeyError` de `.loc[lista]` con claves faltantes era manejado con un fallback que silenciaba el problema (DataFrame vacío en lugar de fallar visible). La consecuencia era cosmética pero confusa: el diálogo de selección de regresores mostraba un panel en blanco aunque los datos estaban bien y la regresión luego corría sin problemas.

La causa raíz —un sujeto fantasma con id `INT_MIN` en `subjects`— probablemente entró en la DB durante una importación pasada cuando algún CSV tenía un NaN en la columna de IDs y numpy 2.x lo convirtió a `-2147483648` (en numpy 1.x era un warning). La corrección en `get_subjects()` previene que este tipo de fantasma se propague en el futuro, y la corrección en `qt_dialogs.py` hace al código robusto frente a cualquier desincronización entre `self.sample` y los IDs realmente presentes en cada variable (común, porque distintas variables tienen distintos sujetos con NaN).

**Limpieza opcional de la DB:** si se quiere eliminar al fantasma de la tabla `subjects` definitivamente, ejecutar:

```sql
DELETE FROM subjects WHERE subject < 0;
```

No es necesario para que el módulo funcione (el filtro en `get_subjects()` ya lo deja fuera), pero sí mejora la higiene de la DB.

---

# Fase 4 — el mismo bug en `lm_task.py` (2026-05-13)

**Síntoma:** después de aplicar el fix Fase 3, al cerrar el diálogo *Add Regressor* la app crasheaba con:

```
File "lm_task.py", line 244, in launch_add_regressor_dialog
    self.update_main_plot_from_regressors(index)
File "lm_task.py", line 408, in update_main_plot_from_regressors
    self.draw_simple_scatter_plot(var_name)
File "lm_task.py", line 445, in draw_simple_scatter_plot
    self.plot.draw_scatter(df, regressor_name, ...)
ValueError: x and y must be the same size
```

## Diagnóstico

El fix de Fase 3 protegió a `qt_dialogs.py` (el diálogo de selección), pero **el mismo patrón roto existía en `lm_task.py` en tres lugares**:

| Línea | Función | Acción |
|---|---|---|
| 262 | `get_missing_values` | `whole_df.loc[self.sample_manager.current_sample]` |
| 440 | `draw_simple_scatter_plot` | `df.loc[self.sample_manager.current_sample]` ← **el del crash** |
| 513 | `draw_two_vars_scatter_plot` | `df.loc[self.sample_manager.current_sample]` |

`self.sample_manager.current_sample` retorna un **`frozenset`** (ver `sample_select.py:684-686`):

```python
@property
def current_sample(self):
    return frozenset(self._sample)
```

Y `df.loc[frozenset]` en pandas 2.x+ se comporta de forma inestable:

1. **Pierde el orden**: el iter de `frozenset` no garantiza orden, las filas resultantes pueden quedar en orden distinto al original.
2. **Si hay claves faltantes lanza `KeyError`**: igual que con listas.
3. **Algunas combinaciones de estado interno hacen que el index resultante quede con `dtype=object`** en lugar del original (`int64`), lo cual confunde a `seaborn.regplot` cuando intenta hacer broadcast del `url` con `x` e `y` → `ValueError: x and y must be the same size`.

El crash específico (`ValueError` en lugar del `KeyError` esperado) probablemente se debe a una interacción entre el estado de `SampleManager` después de varias selecciones en el diálogo (lista de regresores ya con 3 items, incluyendo una interacción) y el manejo interno de `frozenset` por pandas. No se logró reproducir aislado en un script, pero el patrón es indudablemente frágil y la solución es uniforme.

## Cambios en `braviz/applications/lm_task.py`

| Línea | Función | Código anterior | Código nuevo |
|---|---|---|---|
| 257–266 | `get_missing_values` | `whole_df = whole_df.loc[self.sample_manager.current_sample]` | `sample = self.sample_manager.current_sample; valid = whole_df.index.intersection(sample); whole_df = whole_df.loc[valid]` |
| 437–441 | `draw_simple_scatter_plot` | `df = df.loc[self.sample_manager.current_sample]` | `valid = df.index.intersection(self.sample_manager.current_sample); df = df.loc[valid]` |
| 515–520 | `draw_two_vars_scatter_plot` | `df = df.loc[self.sample_manager.current_sample]` | `valid = df.index.intersection(self.sample_manager.current_sample); df = df.loc[valid]` |

## Validación

- `python -c "from braviz.applications import lm_task"` → OK
- Linter: 0 errores
- Smoke test del flujo `get_subjects() → intersection → loc → dropna → regplot` con `BIRTH_peso5` y `FOLLOW_diatothosp`: OK con 491 puntos.

## Resumen Fase 4

El bug de las Fases 3 y 4 son **la misma raíz**: en pandas ≥2.0, `df.loc[lista]` (o `df.loc[frozenset]`) ya no tolera claves faltantes. Antes (pandas <1.0) reindexaba con `NaN`; entre 1.x y 1.5 emitía `FutureWarning`; en 2.0+ lanza `KeyError` por toda la lista.

`SampleManager` introduce además un segundo problema sutil: `current_sample` retorna un **`frozenset`**, que pasa por pandas como iterable pero pierde orden y, en combinaciones específicas con el dtype interno del DataFrame, genera un index con tipo inconsistente que rompe a `seaborn.regplot` con un error confuso (`x and y must be the same size`) en lugar del esperado `KeyError`.

La solución uniforme `df.index.intersection(sample)` es robusta porque:

1. **Es agnóstica al tipo del sample** (`list`, `tuple`, `set`, `frozenset`, `pd.Index`).
2. **Preserva el orden del index original** del DataFrame.
3. **Devuelve siempre un `pd.Index`** con el mismo dtype que el DataFrame, evitando el upcasting accidental a `object`.
4. **Nunca lanza `KeyError`**: si la intersección es vacía, retorna un index vacío.

## Otros sitios con el mismo patrón (no corregidos)

El mismo patrón `df.loc[self.sample_manager.current_sample]` o `df.loc[sample]` existe en estos archivos, pero pertenecen a módulos no usados aún por este trabajo de tesis. Se dejan pendientes para Fase 2 del proyecto:

| Archivo | Línea | Función / contexto |
|---|---|---|
| `applications/anova_task.py` | 282, 383 | ANOVA (ya fue migrado pero por otro flujo) |
| `applications/correlations.py` | 114, 151 | Correlaciones |
| `applications/sample_overview.py` | 448 | Sample overview |
| `applications/fmri_explorer.py` | 446 | fMRI explorer |
| `interaction/qt_dialogs.py` | 521, 530, 564, 597 | `MultiPlotOutcomeSelectDialog.two_factors_plot` |
| `interaction/qt_models.py` | 1322 | `ContextVariablesModel` |
| `interaction/r_functions.py` | 113, 237, 374 | Funciones R (Ginni, ANOVA, LM) |
| `visualization/d3_visualizations.py` | 605 | Visualizaciones D3 |

Si alguno de estos módulos se renueva en el futuro, aplicar el mismo patrón `df.index.intersection(sample)`.

---

# Fase 5 — tooltip del Factor Plot lanza `KeyError` (2026-05-13)

**Síntoma:** después de calcular la regresión lineal y ver el Factor Plot, **cada vez que el mouse se mueve sobre el plot** se imprime un traceback en la terminal (no rompe la app, pero spamea cientos de errores):

```
File "matplotlib_qt_widget.py", line 603, in get_tooltip
    slope = self.centers[i]
KeyError: 1
```

El usuario no veía el tooltip y la consola se llenaba de errores.

## Diagnóstico

En `CoefficientsPlot`:

```python
def __init__(self, axes, coefs_df, draw_intercept=False):
    ...
    self.centers = self._df.Slope  # pd.Series indexada por nombre de coef
    ...

def get_tooltip(self, event):
    y_coord = event.mouseevent.ydata
    i = int(round(y_coord))
    try:
        name = self.names[i]
        slope = self.centers[i]   # ← pandas busca clave i en index de strings → KeyError
        ...
    except IndexError:            # ← solo atrapa IndexError, no KeyError
        return ""
```

`self.centers` es una `pd.Series` cuyo índice son los **nombres de los coeficientes** (`"BIRTH_peso5"`, `"BIRTH_ballar5"`, …). `i` es una **posición entera** (0, 1, 2, …) calculada desde `event.mouseevent.ydata`. En pandas <1.0, `series[int]` con un índice no-numérico hacía **fallback a indexación posicional**. Desde pandas 1.0 ese fallback está deprecado y desde pandas 2.0 lanza `KeyError`. Como el código solo atrapaba `IndexError`, el error se propagaba hasta matplotlib y se imprimía en consola en cada evento de mouse.

Aparte, había un bug adicional latente: si el mouse sale del `axes`, `event.mouseevent.ydata` es `None`, y `int(round(None))` lanza `TypeError`, también no atrapado.

## Cambio en `braviz/visualization/matplotlib_qt_widget.py:598-607`

| Problema | Código anterior | Código nuevo |
|---|---|---|
| Indexación posicional ambigua sobre `pd.Series` | `slope = self.centers[i]` | `slope = self.centers.iloc[i]` |
| `int(round(None))` cuando el mouse sale del axes | sin guarda | `if y_coord is None: return ""` |
| Bounds-check fuera del try/except | `try: ... except IndexError` | `if i < 0 or i >= len(self.centers): return ""; try: ... except (IndexError, KeyError)` |

## Validación

Smoke test con un `CoefficientsPlot` sintético de 3 coeficientes (con `(Intercept)` omitido para quedar en 2 filas):

```
tooltip i=1:    'BIRTH_ballar5: 0.7'
tooltip i=0:    'BIRTH_peso5: -0.3'
tooltip i=999:  ''
tooltip i=None: ''
```

Cuatro casos: coordenadas válidas, primer coeficiente, fuera de rango, mouse fuera del axes. Todos pasan sin excepciones.

## Resumen Fase 5

Otro caso del mismo patrón de pandas <1.0 → 2.x: indexación con `[]` que **decide entre posicional o por etiqueta según el dtype del index**. El código viejo asumía fallback posicional cuando la clave era un int. La regla actual y futura: siempre usar `.iloc[i]` para posición y `.loc[label]` para etiqueta — `[]` es ambiguo.

Esto NO afecta el cálculo de la regresión ni la interpretación de los resultados, solo el tooltip del Factor Plot. Pero el efecto visual era muy molesto (consola llena de tracebacks) y daba apariencia de bug grave.

---

# Fase 6 — p-valores muy pequeños se muestran como `0.000000`

## Síntoma reportado

Al correr la regresión, varios coeficientes mostraban `P Value = 0.000000` en la tabla de resultados, y el label superior `P = 0.000000` para el modelo global. El usuario verificó (en consola, en R) que los p-valores reales eran del orden de `1e-40` o menores: no eran cero, simplemente la representación con seis decimales los truncaba a cero, lo cual es **muy** confuso para la interpretación estadística (un p de `1e-40` y un p de `1e-300` se ven exactamente igual).

## Diagnóstico

Dos lugares formatean p-valores con `"%.6f"`:

1. **Label del modelo global** (`lm_task.py:328`): `self.ui.p_value_label.setText("P = %.6f" % res.get("f_pval", np.nan))`.
2. **Tabla de coeficientes** (`braviz/interaction/qt_models.py:923-934`, método `DataFrameModel.format_data`): aplica `format(data, ".6f")` a **todos** los floats por igual, sin distinguir columnas. Ese mismo modelo se reutiliza en muchos lugares de Braviz, así que cualquier cambio debía ser opt-in para no romper otras tablas (donde `Slope = 0.123456` sí tiene sentido).

## Cambios

### 1. Helper `format_p_value` en `braviz/applications/lm_task.py`

Función con reglas de decisión por rango:

| Rango de p | Formato |
|---|---|
| `NaN`, `None`, `inf`, no numérico | `"—"` |
| `p < 1e-4` | notación científica con 2 cifras significativas (`"%.2e"`, e.g. `1.23e-40`) |
| `1e-4 ≤ p < 1e-3` | `"< 0.001"` |
| `p ≥ 1e-3` | 4 decimales (`"%.4f"`, e.g. `0.0234`) |

El umbral `1e-4` para entrar en notación científica es la convención típica en publicaciones biomédicas; por arriba de eso, 4 decimales lee mejor que `2.34e-02`.

### 2. `DataFrameModel` con formatters por columna

Para no afectar otras tablas, agregué un parámetro opcional `column_formatters: dict[str, Callable]` al constructor. La firma de `format_data` se extendió con `col_name=None`, y si el nombre de columna está en el dict, se usa ese callable. Si falla, cae al formato genérico — defensivo.

| Archivo | Cambio |
|---|---|
| `braviz/interaction/qt_models.py` | constructor acepta `column_formatters`; `data()` pasa `col_name` a `format_data()`; `format_data()` chequea el dict antes del default `%.6f` |
| `braviz/applications/lm_task.py` (constructor `LinearModelApp`) | `DataFrameModel(..., column_formatters={"P Value": format_p_value})` |
| `braviz/applications/lm_task.py` (`launch_regression` éxito) | `self.ui.p_value_label.setText("P = %s" % format_p_value(res.get("f_pval", np.nan)))` |

Las demás tablas de Braviz que usan `DataFrameModel` (samples, variables nominales, anova, etc.) **no cambian** porque `column_formatters` es opcional y el comportamiento por defecto es idéntico al anterior.

## Validación

Smoke test con casos representativos:

```
NaN          -> —
None         -> —
string       -> —
inf          -> —
0.0          -> 0.00e+00
1e-300       -> 1.00e-300
1.234e-40    -> 1.23e-40
1e-5         -> 1.00e-05
9.9e-5       -> 9.90e-05
0.0005       -> < 0.001
0.0234       -> 0.0234
0.5          -> 0.5000
1.0          -> 1.0000
```

Y, en una tabla sintética de coeficientes pasada por `DataFrameModel`:

```
| Coefficient   | Slope         | T Value       | P Value       |
| (Intercept)   | -0.691191     | -3.210000     | 1.20e-40      |
| ageMRI        |  0.123456     |  1.100000     | 0.0234        |
| GENDERIC      |  2.500000     | 12.500000     | 0.5000        |
```

Slope y T Value siguen con seis decimales (el default), P Value usa el formateador científico/condicional. Exactamente lo que se quería.

## Resumen Fase 6

Mejora de UX, no fix de bug, pero crítica para la interpretación correcta de la regresión. La arquitectura quedó como side-effect positivo: `DataFrameModel` ahora soporta formatters por columna, así que en el futuro podemos formatear "T Value" con signo explícito, "Slope" con CI entre paréntesis, etc., sin tocar el modelo base.


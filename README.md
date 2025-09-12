# App.py - Carga y exploración básica de series DICOM

Este repositorio contiene un script simple para explorar series DICOM del proyecto Braviz: carga una carpeta, detecta la mejor serie, muestra un resumen y permite visualizar en 2D por capas o en 3D.

## Requisitos
- Python 3.9+
- pip y venv

## Instalación
Desde la carpeta del proyecto:
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install pydicom numpy matplotlib plotly
```

## Cómo ejecutar
- Menú interactivo:
```bash
.venv/bin/python App.py
```
- Cargar una carpeta directamente (omite el paso 1 del menú):
```bash
.venv/bin/python App.py -d /ruta/completa/a/tu/carpeta/Dicom
```
Ejemplos de rutas válidas:
```text
./1322/Dicom
/Users/tu_usuario/.../Test/1322/Dicom
```

## Menú (opciones)
1) Cargar datos (ruta de directorio)
- Pide una ruta a un directorio que contenga archivos DICOM (relativa o absoluta).

2) Ver resumen y explicaciones
- Muestra:
  - Slices cargados: imágenes apiladas con la misma forma.
  - Volumen (slices, filas, columnas): tamaño del volumen (Z, Y, X).
  - Spacing (dz, dy, dx) en mm: distancia entre cortes y tamaño del píxel.
  - Formas únicas detectadas y cuántas fueron omitidas por no coincidir.

3) Ver metadatos (primer slice)
- Paciente, ID, fecha de estudio, modalidad, tamaño (Rows/Columns), PixelSpacing y SliceThickness.

4) Visualizar 2D por capas (Matplotlib)
- Abre una ventana con el slice actual y un slider para navegar por Z.
- También puedes usar ↑/↓ o teclas J/K.
- El aspecto respeta la geometría física (usa dy/dx).

5) Visualizar 3D (Plotly)
- Abre una visualización volumétrica simple en el navegador.
- Para mantener la fluidez se aplica downsampling automático.

6) Salir
- Finaliza el programa.

## Guía para interpretar la salida
- Volumen (slices, filas, columnas):
  - slices (Z): cantidad de cortes.
  - filas/columnas (Y/X): alto y ancho de cada imagen en píxeles.
- Spacing (dz, dy, dx) en mm:
  - dz: distancia física entre cortes en el eje Z.
  - dy/dx: tamaño físico del píxel en Y y X.
- Omitidos por forma distinta:
  - Si hay imágenes con tamaños distintos (por ejemplo, 512x512 vs 80x80), se omiten para apilar un volumen consistente; se toma la forma más común.

## Sobre las "series" DICOM y la resolución
- Una carpeta DICOM puede contener varias series (p. ej., Localizer/Scout, T1, T2, etc.). Cada serie tiene su `SeriesInstanceUID` y normalmente una resolución diferente.
- El programa ahora agrupa por `SeriesInstanceUID` y elige automáticamente la mejor serie:
  - Prefiere series que NO sean Localizer/Scout (lo detecta por `SeriesDescription`/`ImageType`).
  - Entre las candidatas, elige la de mayor resolución (mayor área: filas × columnas). Si empatan, selecciona la que tiene más imágenes.
- En el resumen se listan todas las series detectadas con:
  - Descripción, cantidad de instancias y la forma objetivo (alto×ancho).
  - Cuál fue la serie seleccionada.

### ¿Por qué algunas imágenes se omiten?
- Dentro de una misma serie puede haber imágenes con tamaños distintos (miniaturas, scouts mezclados o reconstrucciones adicionales). Para poder apilar un volumen 3D consistente, se toma la forma más frecuente y las demás se omiten.
- En "Formas únicas detectadas" verás cuántas imágenes hay de cada tamaño para entender si hubo omisiones.

### ¿Aún ves baja calidad?
- Verifica en el resumen que la serie seleccionada sea la esperada (por ejemplo, la T1 de 512×512 y no una miniatura de 80×80).
- Si la carpeta mezcla varias series y quieres forzar una en particular, abre un issue o solicita que agreguemos un selector de serie en el menú.

## Solución de problemas
- "Directorio no encontrado / vacío / sin archivos": revisa la ruta y que contenga DICOMs.
- El editor marca errores de importación: selecciona el intérprete `.venv/bin/python` (Python: Select Interpreter) o instala dependencias dentro del venv.
 - Para 3D: si no se abre, verifica que `plotly` esté instalado y que el navegador permita abrir nuevas pestañas.

## Notas
- No recorre subcarpetas: apunta a la carpeta que contiene directamente los DICOMs.
- Archivos no DICOM o corruptos se ignoran.

## Tecnologías utilizadas
- Python 3.9+: lenguaje principal.
- pydicom: lectura de metadatos y píxeles DICOM (`dcmread`, `dataset.pixel_array`).
- numpy: manejo de arreglos y normalización de intensidades.
- matplotlib: visualización 2D por capas con slider y navegación por teclado.
- plotly: visualización volumétrica 3D simple en el navegador.

### Cómo se usan en el código
- `pydicom` se usa en `load_series` para leer cada archivo, agrupar por `SeriesInstanceUID`, extraer `pixel_array` y metadatos como `PixelSpacing`, `SliceThickness`, `ImagePositionPatient`.
- `numpy` apila las imágenes en `stack` (Z, Y, X) y calcula percentiles para el contraste.
- `matplotlib` se usa en `visualize_slices_2d` para mostrar un slice y un `Slider` que cambia el índice Z. También habilitamos teclas ↑/↓ o J/K.
- `plotly` se usa en `visualize_volume_3d` para una vista de volumen con downsampling automático para que sea interactiva.

## ¿Qué es Braviz?
Braviz es el proyecto de grado enfocado en visualizar y explorar estudios de neuroimagen de forma sencilla y didáctica. Este módulo es una pieza de esa herramienta: permite cargar series DICOM de resonancia/TC, entender sus metadatos clave y navegar por el volumen (2D/3D) para análisis iniciales. La prioridad es la claridad para usuarios no expertos, por eso el resumen explica dimensiones, spacing y por qué algunas imágenes se omiten.

---

## Explicación del flujo del código (alto nivel)
1. `load_series(dir)`
   - Lee los DICOMs del directorio, agrupa por `SeriesInstanceUID` y detecta cuál serie no es Localizer/Scout y tiene mayor resolución.
   - Ordena los cortes por Z usando `ImagePositionPatient[2]` o, si falta, `InstanceNumber`.
   - Extrae `pixel_array`, cuenta las formas y apila solo la forma más frecuente en `stack` con forma `(slices, rows, cols)`.
   - Calcula `spacing = (dz, dy, dx)` a partir de `SpacingBetweenSlices`/`SliceThickness` y `PixelSpacing`.
   - Retorna `state` con el volumen, el spacing y estadísticas para el resumen.

2. `print_summary(state)` y `print_metadata(state)`
   - `print_summary` muestra dimensiones del volumen, spacing y series detectadas/seleccionada.
   - `print_metadata` imprime metadatos clínicos básicos del primer slice (paciente, modalidad, geometría, etc.).

3. `visualize_slices_2d(state)`
   - Abre un visor 2D con slider y navegación por teclado (↑/↓ o J/K).
   - Ajusta contraste por percentiles y respeta la geometría física con `aspect = dy/dx`.

4. `visualize_volume_3d(state)`
   - Genera una visualización volumétrica 3D con normalización a [0,1] y downsampling para mantener la interactividad.

5. `menu_loop(dir)`
   - Orquesta el flujo por opciones: cargar, ver resumen, ver metadatos, visualizar 2D/3D y salir.

### Heurística de selección de serie
- Se descartan series que parezcan Localizer/Scout (por `SeriesDescription` o `ImageType`).
- Entre las restantes, se escoge la de mayor resolución (área = filas × columnas).
- Si hay empate, se prioriza la serie con más instancias (más cortes).

### Campos DICOM clave utilizados
- `SeriesInstanceUID`, `SeriesDescription`, `ImageType`, `ImagePositionPatient`, `InstanceNumber`, `PixelSpacing`, `SliceThickness`, `SpacingBetweenSlices`, `Rows`, `Columns`.

### Ejecución rápida (TL;DR)
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install pydicom numpy matplotlib plotly
.venv/bin/python App.py -d /ruta/a/tu/carpeta/Dicom
```

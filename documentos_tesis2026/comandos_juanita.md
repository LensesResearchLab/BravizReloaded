### 1. Diagnóstico de 2to3 (solo lectura, no modifica nada)

```
python -m lib2to3 braviz/readAndFilter/
```

Analiza los archivos Python 2 de la carpeta y muestra un diff con los cambios que haría (xrange -> range, iteritems -> items, unicode -> str, etc.), pero **no modifica** ningún archivo. Sirve para revisar antes de aplicar. Se debe ejecutar desde la carpeta `BravizReloaded/`.

### 2. Aplicar cambios de 2to3 (modifica archivos)

```
python -m lib2to3 -w braviz/readAndFilter/
```

Igual que el anterior pero con `-w` (write). **Aplica los cambios** directamente en los archivos y crea copias de respaldo `.bak` del código original. Se debe ejecutar desde la carpeta `BravizReloaded/`.

### 3. Eliminar archivos de respaldo .bak

```
Get-ChildItem -Path "braviz\readAndFilter\" -Filter "*.bak" -Recurse | Remove-Item -Force
```

Elimina los archivos `.bak` que `2to3` creó como respaldo del código original. Se ejecuta después de verificar que los cambios están bien. Se debe ejecutar desde la carpeta `BravizReloaded/`.

### 4. Verificar sintaxis de archivos migrados (solo lectura)

```
python -m compileall braviz/readAndFilter/
python -m compileall braviz/interaction/qt_guis/
python -m compileall braviz/
```

Revisa que todos los archivos `.py` de las carpetas indicadas tengan **sintaxis válida** de Python 3. No ejecuta el código ni necesita dependencias instaladas. Si un archivo tiene error de sintaxis, muestra la línea exacta del problema. Si todo está bien, solo lista los archivos con `Compiling '...'` sin errores. Se debe ejecutar desde la carpeta `BravizReloaded/`.

**Nota:** `compileall` solo detecta errores de **sintaxis**, no errores de runtime como `np.bool` (NumPy 2.0) o imports que no existen. Para eso se necesitan otras verificaciones.

### 5. Script de migración PyQt4 -> PyQt5 para qt_guis/

**Diagnóstico** (solo muestra qué cambiaría, no modifica nada):
```
python scripts/migrate_pyqt4_to_pyqt5.py
```

**Aplicar cambios:**
```
python scripts/migrate_pyqt4_to_pyqt5.py --apply
```

Migra automáticamente los ~50 archivos generados por Qt Designer en `braviz/interaction/qt_guis/`. Hace 6 transformaciones: cambia import PyQt4→PyQt5, elimina boilerplate `_fromUtf8` y `_translate`, mueve widgets de `QtGui` a `QtWidgets`, y reemplaza `.setMargin()` por `.setContentsMargins()`. Se debe ejecutar desde la carpeta `BravizReloaded/`.

### 6. Verificar residuos de PyQt4 con grep (solo lectura)

```
rg "from PyQt4|import PyQt4" braviz/interaction/qt_guis/ --glob "*.py"
rg "_fromUtf8" braviz/interaction/qt_guis/ --glob "*.py"
rg "\.setMargin\(" braviz/interaction/qt_guis/ --glob "*.py"
```

Busca si quedó algún rastro de PyQt4 después de ejecutar el script de migración. Si no devuelve resultados, la migración fue exitosa. No necesita dependencias instaladas. Se debe ejecutar desde la carpeta `BravizReloaded/`.

### 7. Configurar mini dataset con paciente 330 (una sola vez)

```
python scripts/setup_mini_dataset.py
```

Crea la estructura de carpetas que kmc400 espera usando **hardlinks** a los datos del paciente 330 en `C:\Users\JUANITA\Tesis\330\330`. No duplica archivos (0 bytes extra). Crea:
- `C:\Users\JUANITA\Tesis\mini_kmc400\` — datos estáticos (freeSurfer, nii, modelos, tractografía, spm)
- `C:\Users\JUANITA\Tesis\mini_kmc400_dynamic\` — BD SQLite con sujeto 330 y variables mínimas
- Agrega sección `[PCJuanita]` en `kmc400_hosts.cfg`
- Cambia `default_subject` a 330 en `braviz.cfg`

Se debe ejecutar desde la carpeta `BravizReloaded/`.

### 8. Ejecutar Subject Overview con el mini dataset

```
python -m braviz.applications.subject_overview.app
```

Abre Subject Overview con los datos del paciente 330. Requiere tener las dependencias instaladas (`pip install -e .` o las de `requirements.txt`). Se debe ejecutar desde la carpeta `BravizReloaded/`.

### 9. Ejecutar Braviz Menu3 y configurar R (solo para este PC)

Antes de arrancar el menú de Braviz, configura las variables de entorno de R **en la misma terminal**, ya que la ruta de R puede ser distinta en cada computador. Para este PC, haz:

```powershell
$env:R_HOME = "C:\Program Files\R\R-4.5.3"
$env:PATH = "C:\Program Files\R\R-4.5.3\bin\x64;$env:PATH"
```

Luego, sin cerrar ni abrir otra ventana, activa el entorno virtual y ejecuta el menú3 de Braviz:

```powershell
.\.venv\Scripts\Activate.ps1
python -m braviz.applications.braviz_menu3
```

> **Notas:**
> - Estas variables son necesarias para que `rpy2` funcione y encuentre R correctamente.
> - Si tienes otra versión, cambia la ruta en consecuencia.
> - Siempre ejecuta estos comandos en la misma terminal antes de lanzar Braviz Menu3 para evitar errores de R no encontrado.
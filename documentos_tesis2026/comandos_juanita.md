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
```

Revisa que todos los archivos `.py` de las carpetas indicadas tengan **sintaxis válida** de Python 3. No ejecuta el código ni necesita dependencias instaladas. Si un archivo tiene error de sintaxis, muestra la línea exacta del problema. Si todo está bien, solo lista los archivos con `Compiling '...'` sin errores. Se debe ejecutar desde la carpeta `BravizReloaded/`.
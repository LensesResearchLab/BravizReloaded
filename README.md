# DICOM / MRI Viewer Application

Una aplicación en Python para visualizar imágenes médicas (DICOM y NIfTI) con capacidades de renderizado 2D y 3D.

## Características

- **Soporte Multi-Formato:**
  - Carga series DICOM crudas (ej. carpetas `93`, `1322`) con **detección automática de modalidades** (T1, T2, FLAIR, fMRI, DTI, etc.).
  - Carga volúmenes procesados NIfTI (ej. `906`, `330`) como volúmenes anatómicos limpios.
- **Gestión de Pacientes y Modalidades:**
  - **Deep Scan al inicio:** Escaneo profundo de la carpeta `Dicoms` para indexar todas las series disponibles por paciente.
  - **Interfaz de doble columna:** Separación clara entre datos **Procesados (NIfTI)** y **Crudos (DICOM)**, cada uno con su propio buscador.
  - Para DICOM crudo, selector de **modalidad/serie** (ej. FLAIR, MEMORIA, COORDINACION, DTI) antes de pasar al visor.
- **Visualizador 2D:**
  - Navegación por ejes Axial, Sagital y Coronal mediante un combo y slider de cortes.
  - **Selector de colormap:** `gray`, `bone`, `jet`, `hot`, `cool`, `viridis`, `magma`, `inferno`.
  - **Regla de medición:** herramienta interactiva de dos clics que muestra la distancia exacta en milímetros sobre la imagen.
  - Estilo visual coherente con modo oscuro / claro.
- **Visualizador 3D:**
  - **Control de planos ortogonales:** selección independiente de visibilidad para ejes Sagital (X), Coronal (Y) y Axial (Z).
  - **Navegación de cortes:** slider que desplaza el plano activo a lo largo del volumen.
  - **Volume Rendering real 3D:** modo opcional `Volume 3D` que muestra el cerebro como un volumen completo con:
    - Curva de opacidad que oculta aire/fondo y resalta tejido.
    - Slider de opacidad global para ajustar transparencia.
    - Mismo selector de colormap que el visor 2D.
  - **Marcador 3D interactivo:** botón `Pick Crosshair` para colocar un marcador esférico rojo en el volumen, con slider `Marker Size` para ajustar su tamaño; ideal para resaltar regiones de interés durante la exploración.
  - Navegación libre en el espacio 3D (rotación, zoom, paneo) vía PyVista/VTK.
- **Interfaz y experiencia de usuario:**
  - **Pestañas principales:** 
    - `Patient Data` (selección y carga de datos),
    - `Learn (Bibliography)` (explicación de DICOM y modalidades),
    - `Settings` (apariencia).
  - **Selector de tema global:** opción entre **Dark (Black)** y **Light (White)** que afecta a toda la aplicación (paneles, listas, botones, visor).
  - Diseño moderno con paneles redondeados, colores diferenciados para datos Raw/Procesados y barra superior compacta en el visor para maximizar el área útil de visualización.
  - **Botón Improve Quality:** permite re-muestrear el volumen actual a vóxeles isótropos para mejorar la visualización 3D, especialmente en secuencias con cortes gruesos (FLAIR/DTI/fMRI).
  - **Botón Export NIfTI:** permite guardar el volumen actual (RAW o procesado) como archivo NIfTI (`.nii` o `.nii.gz`) para su uso en otros programas (FSL, SPM, FreeSurfer, etc.).

## Notas Técnicas sobre Visualización (¿Por qué algunas imágenes se ven "pixeladas"?)

Al visualizar datos médicos crudos (Raw DICOM) en el visor 3D, es posible notar diferencias de calidad notables entre distintas modalidades. Esto **no es un error de la aplicación**, sino una representación fiel de la naturaleza física de los datos adquiridos por el resonador.

### 1. El Problema de la Anisotropía (Caso FLAIR)
Algunas secuencias clínicas como FLAIR se adquieren con "cortes gruesos" para ahorrar tiempo.
*   **Resolución:** Tienen alta definición en el plano 2D (ej. 0.5mm x 0.5mm), pero un espacio muy grande entre cada corte (ej. 5mm o 6mm).
*   **Efecto Visual:** Al reconstruir el volumen 3D, el visor debe llenar esos espacios vacíos de 5mm. Como no existen datos reales ahí, la imagen puede verse estirada, con efecto de "persiana" o borrosa en los bordes laterales.

### 2. Baja Resolución Nativa (Caso fMRI / DTI)
Las imágenes funcionales (Coordinación, Memoria, etc.) y de Difusión (DTI) priorizan la velocidad de captura sobre la belleza anatómica.
*   **Resolución:** Son matrices muy pequeñas, típicamente de **64x64** o **80x80** píxeles (comparado con los 512x512 de una estructural T1).
*   **Efecto Visual:** Al expandir una imagen tan pequeña al tamaño de un cerebro real en 3D, los píxeles se hacen evidentes, pareciendo bloques gigantes (efecto "Minecraft") o manchas borrosas.
*   **Nota:** Braviz Reloaded procesa automáticamente estos volúmenes 4D para extraer la anatomía estática y ajusta el contraste automáticamente para maximizar la visibilidad, pero la limitación de resolución es intrínseca al estudio médico.

## Soluciones Potenciales para Mejorar la Visualización

Aunque Braviz muestra los datos tal como son (fidelidad clínica), existen tres niveles de procesamiento científico que pueden "arreglar" visualmente estos problemas:

### 1. Solución Matemática: Re-muestreo Isotrópico (Interpolación)
*   **Cómo funciona:** Utiliza algoritmos matemáticos (interpolación cúbica o lineal) para crear nuevos cortes artificiales entre los originales, rellenando los huecos vacíos (ej. convertir vóxeles de 0.5x0.5x6mm a 1x1x1mm).
*   **Pros:** Recupera la forma redonda y correcta del cerebro en 3D.
*   **Contras:** Introduce un leve desenfoque (blur) en los datos inventados.
*   *Viabilidad:* Implementable directamente en la aplicación con librerías como `scipy`.

### 2. Solución Clínica (Gold Standard): Co-registro (Image Registration)
*   **Cómo funciona:** No se visualiza la imagen funcional sola. Se toma una imagen estructural de alta calidad (T1) del mismo paciente y se fusiona/superpone la imagen funcional (fMRI) encima como un mapa de calor.
*   **Pros:** Combina la alta definición anatómica con la información funcional.
*   **Contras:** Requiere algoritmos complejos de alineación espacial (transformaciones afines) y mayor tiempo de procesamiento.

### 3. Solución Moderna: Super-Resolución con IA
*   **Cómo funciona:** Utiliza redes neuronales profundas (Deep Learning) entrenadas con miles de escaneos cerebrales para predecir y generar los detalles de alta resolución que faltan en la imagen original.
*   **Pros:** Resultados visualmente impresionantes y nítidos.
*   **Contras:** Computacionalmente costoso y requiere modelos pre-entrenados.

## Estructura del Código

El código sigue una arquitectura modular distribuida por responsabilidades:

```
.
├── src/
│   ├── core/           # Lógica de Negocio y Datos
│   │   └── data_loader.py  # Escaneo y carga de DICOM/NIfTI
│   ├── ui/             # Interfaz de Usuario (PyQt6)
│   │   ├── main_window.py          # Ventana principal y navegación
│   │   ├── series_selection_widget.py # Selector de modalidades
│   │   ├── viewer_2d.py            # Widget de visualización 2D
│   │   └── viewer_3d.py            # Widget de visualización 3D (PyVista)
│   └── main.py         # Punto de entrada
├── Dicoms/             # Carpeta de datos (se asume existente)
└── requirements.txt    # Dependencias
```

## Instalación y Ejecución

### 1. Prerrequisitos

Asegúrate de tener Python 3.8+ instalado.

### 2. Instalar Dependencias

Ejecuta el siguiente comando en tu terminal para instalar las librerías necesarias:

```bash
pip install -r requirements.txt
```

### 3. Ejecutar la Aplicación

```bash
python src/main.py
```

La aplicación buscará automáticamente una carpeta `Dicoms` en el directorio actual. Si tus datos están en otro lugar, puedes modificar la ruta en `src/ui/main_window.py` o mover la carpeta.

## Librerías Principales

- **PyQt6:** Framework para la interfaz gráfica de escritorio.
- **Pydicom:** Lectura estándar de archivos .dcm.
- **Nibabel:** Lectura de neuroimágenes comprimidas .nii.gz.
- **Matplotlib:** Renderizado de cortes 2D.
- **PyVista / VTK:** Visualización científica 3D de alto rendimiento e interacción Qt.

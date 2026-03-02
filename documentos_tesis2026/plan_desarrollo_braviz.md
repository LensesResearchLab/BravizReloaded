---
name: Plan Desarrollo Braviz
overview: Plan de desarrollo de 8 semanas para 2 personas enfocado en migrar Braviz a Python 3.12 y refactorizar Subject Overview con arquitectura modular, priorizando solo la infraestructura mínima necesaria para que Subject Overview funcione.
todos:
  - id: sem1-syntax
    content: "Semana 1: Migracion sintactica Python 2 -> 3 en todo el codebase (ambos en paralelo, dividido por modulos)"
    status: pending
  - id: sem2-pyqt
    content: "Semana 2: Migracion PyQt4 -> PyQt5 completa (qt_guis + logica de aplicacion)"
    status: pending
  - id: sem3-data-arch
    content: "Semana 3: Capa de datos funcional con tests (Juanita) + Diseno arquitectura modular Subject Overview (Felipe)"
    status: pending
  - id: sem4-so-impl
    content: "Semana 4: Implementacion SubjectDataService (Juanita) + View/Controller (Felipe)"
    status: pending
  - id: sem5-vtk
    content: "Semana 5: Integracion VTK 3D viewer + visualizaciones en Subject Overview"
    status: pending
  - id: sem6-advanced
    content: "Semana 6: Tractografia, estructuras, escenarios y menu principal"
    status: pending
  - id: sem7-test-doc
    content: "Semana 7: Pruebas con datos reales + documentacion tecnica"
    status: pending
  - id: sem8-buffer
    content: "Semana 8: Buffer, correccion de bugs, pulido y entrega"
    status: pending
isProject: false
---

# Plan de Desarrollo: Modernización de Braviz

## Alcance definido

El foco es **Subject Overview + infraestructura mínima**. Esto implica que los siguientes módulos deben funcionar:

- **Core de datos**: `readAndFilter/` (lectura de NIfTI, FreeSurfer, tabular data, caché)
- **Visualización**: `visualization/subject_viewer.py`, `visualization/simple_vtk.py`
- **Interacción**: widgets Qt necesarios para Subject Overview, modelos Qt
- **Subject Overview**: la aplicación en sí (`applications/subject_overview.py`)
- **Menú principal**: `braviz_menu3.py` (mínimo para lanzar Subject Overview)
- **Mensajería ZMQ**: solo lo necesario para comunicación básica

Las demás aplicaciones (ANOVA, correlaciones, fMRI explorer, ROI builder, etc.) quedan **fuera del alcance**.

## Arquitectura objetivo

```mermaid
graph TB
    subgraph DataLayer [Data Layer]
        Reader[BravizAutoReader]
        Cache[Cache LRU]
        TabData[Tabular Data - SQLite]
        NIfTI[NIfTI Reader - nibabel]
        FS[FreeSurfer Reader]
    end

    subgraph CoreLayer [Core Layer]
        Config[Config Manager]
        Messaging[ZMQ Messaging]
        Transforms[Coordinate Transforms]
    end

    subgraph UILayer [UI Layer - PyQt5]
        SOApp[Subject Overview App]
        SubjectViewer[Subject Viewer - VTK]
        QtModels[Qt Models - MVC]
        QtWidgets[Custom Qt Widgets]
    end

    SOApp --> SubjectViewer
    SOApp --> QtModels
    SOApp --> QtWidgets
    SOApp --> Messaging
    SubjectViewer --> Reader
    Reader --> Cache
    Reader --> NIfTI
    Reader --> FS
    Reader --> TabData
    Reader --> Transforms
    SOApp --> Config
```



## Division del trabajo: Juanita y Felipe

Se divide en dos tracks paralelos que convergen en la semana 5:

- **Track Juanita**: Migración base + capa de datos
- **Track Felipe**: Migración UI + refactorización Subject Overview

---

## Semana 1: Migración sintáctica base (ambos en paralelo)

**Objetivo**: Eliminar TODOS los errores de sintaxis Python 2 del proyecto.

**Juanita** - Migra `readAndFilter/` y `visualization/`:

- Ejecutar `2to3` sobre `braviz/readAndFilter/` y `braviz/visualization/`
- Corregir manualmente: `xrange` -> `range`, `dict.iteritems()` -> `.items()`, `unicode()` -> `str()`, `cPickle` -> `pickle`, `cStringIO` -> `io.StringIO`, `buffer()` -> bytes directo
- Corregir NumPy 2.0: `np.bool` -> `bool`, `np.int` -> `np.int64`, `np.float` -> `np.float64`, `.tostring()` -> `.tobytes()`
- Corregir pandas: `pd.np` -> `np`, `pandas.io.sql` -> `pd.read_sql`
- Archivos clave: [images.py](braviz/readAndFilter/images.py), [tabular_data.py](braviz/readAndFilter/tabular_data.py), [kmc_abstract.py](braviz/readAndFilter/kmc_abstract.py), [filter_fibers.py](braviz/readAndFilter/filter_fibers.py), [surfer_input.py](braviz/readAndFilter/surfer_input.py), [simple_vtk.py](braviz/visualization/simple_vtk.py)

**Felipe** - Migra `interaction/` y `applications/`:

- Ejecutar `2to3` sobre `braviz/interaction/` y `braviz/applications/`
- Mismas correcciones de sintaxis Python 2 -> 3
- Archivos clave: [qt_models.py](braviz/interaction/qt_models.py), [qt_widgets.py](braviz/interaction/qt_widgets.py), [qt_dialogs.py](braviz/interaction/qt_dialogs.py), [subject_overview.py](braviz/applications/subject_overview.py), [braviz_menu3.py](braviz/applications/braviz_menu3.py)

**Entregable semana 1**: Todo el código compila sin `SyntaxError` ni `NameError` por patrones Python 2.

---

## Semana 2: Migración PyQt4 -> PyQt5 (ambos en paralelo)

**Objetivo**: Toda la UI importa y se instancia correctamente con PyQt5.

**Juanita** - Migra archivos generados por Qt Designer (`qt_guis/`):

- Crear script automático para los ~50 archivos de [braviz/interaction/qt_guis/](braviz/interaction/qt_guis/):
  - `from PyQt4` -> `from PyQt5`
  - `QtGui.QWidget/QMainWindow/QLabel/...` -> `QtWidgets.QWidget/...`
  - Eliminar boilerplate `QString.fromUtf8` y `UnicodeUTF8`
- Migrar [braviz/interaction/qt_guis/subject_overview.py](braviz/interaction/qt_guis/subject_overview.py) (UI del módulo crítico)

**Felipe** - Migra archivos de lógica de aplicación:

- Migrar imports PyQt4 -> PyQt5 en archivos de lógica:
  - [subject_overview.py](braviz/applications/subject_overview.py)
  - [qt_models.py](braviz/interaction/qt_models.py) (eliminar `QVariant` de firmas `setData()`)
  - [qt_widgets.py](braviz/interaction/qt_widgets.py)
  - [qt_dialogs.py](braviz/interaction/qt_dialogs.py)
  - [sample_select.py](braviz/interaction/sample_select.py)
  - [connection.py](braviz/interaction/connection.py)
- Migrar VTK binding: `vtk.qt4` -> `vtkmodules.qt` en [subject_viewer.py](braviz/visualization/subject_viewer.py)
- Migrar matplotlib backend: `backend_qt4agg` -> `backend_qt5agg`

**Entregable semana 2**: `from braviz.applications.subject_overview import SubjectOverviewApp` no lanza `ImportError`.

---

## Semana 3: Capa de datos funcional (Juanita) + Arquitectura modular Subject Overview (Felipe)

**Juanita** - Validar y estabilizar la capa de datos:

- Crear entorno virtual con Python 3.12 y `requirements.txt` moderno:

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
  

```

- Verificar que `BravizAutoReader` carga datos correctamente (NIfTI, FreeSurfer)
- Verificar que el sistema de caché ([cache.py](braviz/readAndFilter/cache.py)) funciona con Python 3.12
- Verificar lectura de datos tabulares desde SQLite ([tabular_data.py](braviz/readAndFilter/tabular_data.py))
- Escribir tests mínimos de integración para la capa de datos

**Felipe** - Diseñar e implementar arquitectura modular de Subject Overview:

- Analizar [subject_overview.py](braviz/applications/subject_overview.py) actual e identificar responsabilidades mezcladas
- Diseñar separación en 3 capas con interfaces claras:
  - **SubjectDataService**: carga de datos del sujeto (wrapper sobre BravizAutoReader)
  - **SubjectOverviewController**: lógica de negocio (cambio de sujeto, selección de estructuras, escenarios)
  - **SubjectOverviewView**: interfaz gráfica pura (señales Qt, renderizado)
- Crear los archivos de la nueva arquitectura bajo `braviz/applications/subject_overview/` (paquete):

```
  subject_overview/
  ├── __init__.py
  ├── data_service.py      # SubjectDataService
  ├── controller.py        # SubjectOverviewController
  ├── view.py              # SubjectOverviewView (UI)
  └── app.py               # Punto de entrada, wiring
  

```

**Entregable semana 3**: Lectura de datos verificada con tests. Esqueleto de arquitectura modular definido.

---

## Semana 4: Implementación del Subject Overview modular (ambos)

**Juanita** - Implementar `SubjectDataService`:

- Extraer toda la lógica de carga de datos de `subject_overview.py` al servicio
- Interfaces para: obtener lista de sujetos, cargar datos de un sujeto (imágenes, segmentaciones, tractografía), obtener variables tabulares
- Manejar errores de datos faltantes de forma limpia (no crashear la UI)
- Implementar señales/callbacks para notificar cuando los datos están listos (carga asíncrona si es necesario)

**Felipe** - Implementar `SubjectOverviewView` y `Controller`:

- Reconstruir la UI usando la separación de responsabilidades
- El Controller conecta señales de la View con métodos del DataService
- La View NO accede directamente a BravizAutoReader ni a archivos
- Implementar navegación de sujetos (flechas, teclado)
- Implementar visualización de tabla de sujetos y detalles

**Entregable semana 4**: Subject Overview abre y muestra la lista de sujetos con datos tabulares.

---

## Semana 5: Integración de visualización 3D en Subject Overview (ambos)

**Juanita** - Integrar VTK viewer:

- Verificar que `QVTKRenderWindowInteractor` funciona con PyQt5 + VTK 9
- Integrar [subject_viewer.py](braviz/visualization/subject_viewer.py) en la nueva arquitectura
- Validar renderizado de: volúmenes MRI, superficies FreeSurfer, segmentaciones
- Resolver problemas de threading VTK/Qt si los hay

**Felipe** - Integrar visualizaciones en la View:

- Conectar el viewer VTK al Controller y DataService
- Implementar cambio de modalidad (T1, T2, segmentaciones) desde la UI
- Implementar miniaturas de modalidades disponibles
- Integrar mensajería ZMQ básica (solo cambio de sujeto entre ventanas)

**Entregable semana 5**: Subject Overview muestra visualización 3D del cerebro de un sujeto y permite navegar entre sujetos.

---

## Semana 6: Funcionalidades avanzadas de Subject Overview (ambos)

**Juanita** - Tractografía y estructuras:

- Integrar visualización de fibras DTI en el viewer
- Implementar selección de estructuras (tree model) en la nueva arquitectura
- Verificar carga de bundles de fibras

**Felipe** - Escenarios y menú principal:

- Implementar guardado/carga de escenarios en la nueva arquitectura
- Migrar `braviz_menu3.py` lo mínimo necesario para lanzar Subject Overview
- Asegurar que el flujo Menu -> Subject Overview funciona end-to-end

**Entregable semana 6**: Subject Overview completo con todas sus funcionalidades originales operativas.

---

## Semana 7: Pruebas, validación y documentación (ambos)

**Juanita** - Pruebas con datos reales:

- Probar con dataset KMC40 o KMC400 si está disponible
- Verificar que la carga de todos los tipos de datos es correcta
- Comparar rendimiento antes/después (tiempos de carga, uso de memoria)
- Documentar resultados de validación

**Felipe** - Documentación técnica:

- Documentar la guía de migración (lo que ya está en `MIGRACION_ANALISIS.md` + soluciones aplicadas)
- Documentar la nueva arquitectura modular de Subject Overview (diagramas, interfaces)
- Documentar setup del entorno de desarrollo

**Entregable semana 7**: Sistema validado con datos reales, documentación técnica completa.

---

## Semana 8: Buffer, pulido y entrega (ambos)

- Corregir bugs encontrados en la semana 7
- Pulir la UI de Subject Overview (estilos, responsividad)
- Preparar demo/presentación del proyecto
- Revisión final de la documentación
- Preparar el repositorio para entrega (README actualizado, instrucciones de instalación)

---

## Resumen de la distribución temporal

```mermaid
gantt
    title Plan de Desarrollo Braviz (8 semanas, 2 personas)
    dateFormat YYYY-MM-DD
    axisFormat %d/%m

    section Juanita
    Migracion sintaxis readAndFilter+viz    :a1, 2026-03-02, 7d
    PyQt migration qt_guis                  :a2, after a1, 7d
    Capa datos funcional + tests            :a3, after a2, 7d
    SubjectDataService                      :a4, after a3, 7d
    Integracion VTK viewer                  :a5, after a4, 7d
    Tractografia y estructuras              :a6, after a5, 7d
    Pruebas con datos reales                :a7, after a6, 7d
    Buffer y pulido                         :a8, after a7, 7d

    section Felipe
    Migracion sintaxis interaction+apps     :b1, 2026-03-02, 7d
    PyQt migration logica app               :b2, after b1, 7d
    Arquitectura modular SO                 :b3, after b2, 7d
    View y Controller SO                    :b4, after b3, 7d
    Visualizaciones en View + ZMQ           :b5, after b4, 7d
    Escenarios y menu principal             :b6, after b5, 7d
    Documentacion tecnica                   :b7, after b6, 7d
    Buffer y pulido                         :b8, after b7, 7d
```



## Riesgos principales y mitigacion

- **VTK 9 + PyQt5 + Python 3.12 compatibilidad**: Verificar en semana 1 que la combinación funciona. Si hay problemas, considerar PyQt6 o versiones específicas de VTK.
- **Datos de prueba**: Se necesita acceso a al menos un dataset (KMC40/KMC400) desde la semana 3. Sin datos, no se puede validar.
- **Tiempo ajustado (8 semanas)**: La semana 8 es buffer. Si hay retrasos, se puede recortar funcionalidades avanzadas (tractografía, escenarios) de la semana 6.
- **Division entera silenciosa**: Revisar manualmente cálculos de índices en `readAndFilter/images.py` y `filter_fibers.py` durante semana 1.

## Herramientas de coordinacion recomendadas

- **Git**: Branches por feature, merge a `develop`. Juanita trabaja en `feature/data-layer`, Felipe en `feature/subject-overview-ui`.
- **Reuniones**: Sync diario breve (15 min) + revisión semanal de progreso.
- **Code review**: PRs cruzados antes de merge para mantener calidad.


"""App.py — Explorador sencillo de series DICOM para el proyecto Braviz.

Propósito
---------
Este script permite cargar una carpeta con archivos DICOM de un estudio, agruparlos
por series internas, seleccionar automáticamente la serie más adecuada y generar un
volumen apilado listo para exploración. Incluye un menú interactivo que muestra un
resumen didáctico, metadatos básicos y dos visualizaciones: 2D por capas (Matplotlib)
y 3D volumétrica (Plotly).

Qué hace
--------
- Carga una carpeta con DICOMs, agrupa por serie y elige automáticamente la mejor
  serie (evita Localizer/Scout y prefiere mayor resolución) para apilar un volumen.
- Muestra un resumen interpretado (dimensiones, spacing, formas omitidas, series detectadas
  y cuál fue seleccionada).
- Visualiza el volumen en 2D con slider/teclas y en 3D con downsampling para fluidez.

Supuestos y limitaciones
------------------------
- Se asume una única adquisición por paciente en la carpeta indicada.
- No recorre subcarpetas: debe apuntarse a la carpeta que contiene directamente los .dcm.
- Si hay múltiples series, se listan en el resumen y se selecciona automáticamente la mejor
  según una heurística simple (no Localizer + mayor área de imagen).

Dependencias clave
------------------
- pydicom: lectura de datasets y extracción de `pixel_array` y metadatos.
- numpy: apilado de imágenes y normalización para visualización.
- matplotlib: visor 2D por capas con slider y navegación por teclado.
- plotly: visualización volumétrica 3D ligera en navegador.
"""

import os, argparse, sys, pydicom, numpy as np
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

# GUI (Tkinter) se importa perezosamente en la función main_gui


def z_of(ds: pydicom.dataset.FileDataset) -> float:
    """Obtiene una coordenada Z consistente para ordenar cortes.

    Parámetros
    ----------
    ds: pydicom.dataset.FileDataset
        Dataset DICOM correspondiente a un slice.

    Retorna
    -------
    float
        Coordenada Z (o índice equivalente) que permite ordenar los cortes.

    Detalles
    --------
    - Se prioriza `ImagePositionPatient[2]` (posición física del slice en mm).
    - Si no está disponible, se usa `InstanceNumber` como respaldo, que suele
      correlacionar con el orden de adquisición.
    """

    # Preferir la posición física si existe; usar InstanceNumber como respaldo estable
    return float(ds.ImagePositionPatient[2]) if "ImagePositionPatient" in ds else float(getattr(ds, "InstanceNumber", 0))




def _classify_series_modality(ds: pydicom.dataset.FileDataset) -> str:
    """Intenta clasificar la modalidad/contraste de RM o tipo de serie.

    Usa heurísticas sobre `SeriesDescription`, `ProtocolName`, `ImageType` y `Modality`.
    Devuelve etiquetas como: "T1", "T2", "FLAIR", "DTI", "FA", "MD", "Aparc", "Wmparc",
    "MRI", o "Desconocida".
    """
    desc = str(getattr(ds, "SeriesDescription", "")).upper()
    proto = str(getattr(ds, "ProtocolName", "")).upper()
    itype = "|".join(list(getattr(ds, "ImageType", []))).upper()

    def hay(k: str) -> bool:
        return (k in desc) or (k in proto) or (k in itype)

    if hay("FLAIR"):
        return "FLAIR"
    if hay("T1"):
        return "T1"
    if hay("T2"):
        return "T2"
    if any(hay(k) for k in ("FA", "FRACTIONAL ANISOTROPY")):
        return "FA"
    if any(hay(k) for k in ("MD", "MEAN DIFFUSIVITY")):
        return "MD"
    if any(hay(k) for k in ("DTI", "DIFFUSION")):
        return "DTI"
    if hay("APARC"):
        return "Aparc"
    if hay("WMPARC"):
        return "Wmparc"
    if hay("MR") or str(getattr(ds, "Modality", "")).upper() == "MR":
        return "MRI"
    return "Desconocida"


def list_series_in_dir(series_dir: str) -> Tuple[Optional[List[Dict[str, Any]]], Optional[str]]:
    """Lista series detectadas en un directorio con metadatos para selección en GUI.

    No lee píxeles (rápido); devuelve id, descripción, tamaño aproximado, num de instancias,
    bandera de localizer y etiqueta de modalidad inferida.
    """
    if not os.path.isdir(series_dir):
        return None, f"Directorio no encontrado: {series_dir}"

    entries = [f for f in os.listdir(series_dir) if not f.startswith(".")]
    paths = [os.path.join(series_dir, f) for f in entries if os.path.isfile(os.path.join(series_dir, f))]
    if not paths:
        return None, f"No se encontraron archivos en: {series_dir}"

    datasets_hdr: List[pydicom.dataset.FileDataset] = []
    for p in paths:
        try:
            datasets_hdr.append(pydicom.dcmread(p, stop_before_pixels=True))
        except Exception:
            # ignorar archivos no DICOM
            pass
    if not datasets_hdr:
        return None, "No se pudieron leer encabezados DICOM válidos."

    def series_key(ds: pydicom.dataset.FileDataset) -> str:
        sid = getattr(ds, "SeriesInstanceUID", None)
        if sid is None:
            sid = f"{getattr(ds, 'StudyInstanceUID', 'NA')}|{getattr(ds, 'SeriesNumber', '0')}"
        return str(sid)

    groups: Dict[str, List[pydicom.dataset.FileDataset]] = {}
    for ds in datasets_hdr:
        groups.setdefault(series_key(ds), []).append(ds)

    series_list: List[Dict[str, Any]] = []
    for sid, dss in groups.items():
        # Orden estable para tomar un ejemplo representativo
        try:
            dss.sort(key=z_of)
        except Exception:
            pass
        sample = dss[0]
        desc = str(getattr(sample, "SeriesDescription", "Sin descripción"))
        itype = "".join(getattr(sample, "ImageType", []))
        is_localizer = any(k in desc.upper() for k in ("LOCALIZER", "SCOUT")) or "LOCALIZER" in itype.upper()
        modality_label = _classify_series_modality(sample)
        # tamaño aproximado
        shape = None
        try:
            r = int(getattr(sample, "Rows", 0))
            c = int(getattr(sample, "Columns", 0))
            if r and c:
                shape = (r, c)
        except Exception:
            shape = None
        series_list.append({
            "id": sid,
            "description": desc,
            "num_instances": len(dss),
            "target_shape": shape,
            "is_localizer": is_localizer,
            "modality_label": modality_label,
        })

    def sort_key(info: Dict[str, Any]) -> Tuple[int, int, int]:
        area = (info["target_shape"][0] * info["target_shape"][1]) if info["target_shape"] else 0
        return (0 if info["is_localizer"] else 1, area, info["num_instances"])

    series_list.sort(key=sort_key, reverse=True)
    return series_list, None


def load_series(series_dir: str, preferred_series_id: Optional[str] = None) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """Carga una serie DICOM desde un directorio y la apila en un volumen.

    Qué hace
    --------
    - Lee todos los archivos DICOM válidos del directorio (no recorre subcarpetas).
    - Agrupa por serie (p. ej., T1, T2, Localizer) usando `SeriesInstanceUID`.
    - Elige una serie candidata (evitando Localizer/Scout) con mayor resolución.
    - Ordena los cortes por Z y apila solo aquellos con la forma "objetivo"
      (alto x ancho) más frecuente para evitar errores de apilado.

    Parámetros
    ----------
    series_dir: str
        Ruta a un directorio que contiene directamente archivos .dcm.

    Retorna
    -------
    Tuple[Optional[Dict[str, Any]], Optional[str]]
        - state: diccionario con el volumen y metadatos si todo salió bien.
        - error: mensaje de error si algo falló (y `state` será None).

    Estructura de `state`
    ---------------------
    - dir: ruta del directorio procesado.
    - datasets: lista de datasets (solo los que coinciden con la forma objetivo).
    - stack: ndarray (Z, Y, X) con los píxeles apilados.
    - spacing: tupla (dz, dy, dx) en mm.
    - target_shape: tupla (alto, ancho) más frecuente encontrada.
    - unique_shapes: dict {"(alto, ancho)": cuenta} para diagnóstico.
    - num_slices_total / loaded / failed_read / skipped_shape: contadores.
    - series_overview: resumen de todas las series detectadas.
    - series_chosen: descripción de la serie finalmente utilizada.
    """
    if not os.path.isdir(series_dir):
        return None, f"Directorio no encontrado: {series_dir}"

    entries = [f for f in os.listdir(series_dir) if not f.startswith(".")]
    if not entries:
        return None, f"Directorio vacío: {series_dir}"

    paths = [os.path.join(series_dir, f) for f in entries if os.path.isfile(os.path.join(series_dir, f))]
    if not paths:
        return None, f"No se encontraron archivos en: {series_dir}"

    datasets: List[pydicom.dataset.FileDataset] = []
    failed_reads = 0
    for p in paths:
        try:
            ds = pydicom.dcmread(p)
            datasets.append(ds)
        except Exception:
            failed_reads += 1

    if not datasets:
        return None, "No se pudieron leer archivos DICOM válidos en el directorio."

    # --- Agrupar por serie para evitar mezclar estudios o localizers ---
    def series_key(ds: pydicom.dataset.FileDataset) -> str:
        sid = getattr(ds, "SeriesInstanceUID", None)
        if sid is None:
            # Respaldo: combinar estudio + número de serie
            sid = f"{getattr(ds, 'StudyInstanceUID', 'NA')}|{getattr(ds, 'SeriesNumber', '0')}"
        return str(sid)

    groups: Dict[str, List[pydicom.dataset.FileDataset]] = {}
    for ds in datasets:
        groups.setdefault(series_key(ds), []).append(ds)

    # Preparar información por serie: forma más frecuente, resolución y si parece Localizer
    series_infos: List[Dict[str, Any]] = []
    for sid, dss in groups.items():
        # Orden temporal por Z para extraer arrays de forma estable y reproducible
        dss.sort(key=z_of)
        arrays = []
        for ds in dss:
            try:
                arrays.append(ds.pixel_array.shape)
            except Exception:
                continue
        shape_counts = Counter(arrays)
        target_shape = shape_counts.most_common(1)[0][0] if shape_counts else None
        area = (target_shape[0] * target_shape[1]) if target_shape else 0
        image_type = "".join(getattr(dss[0], "ImageType", []))
        # Heurística: detectar localizer por descripción o por ImageType
        is_localizer = any(k in str(getattr(dss[0], "SeriesDescription", "")).upper() for k in ("LOCALIZER", "SCOUT")) or "LOCALIZER" in image_type.upper()
        desc = str(getattr(dss[0], "SeriesDescription", "Sin descripción"))
        series_infos.append({
            "id": sid,
            "description": desc,
            "num_instances": len(dss),
            "target_shape": target_shape,
            "area": area,
            "is_localizer": is_localizer,
        })

    # Elegir la mejor serie: evitar localizer, preferir mayor resolución; si empata, la que tiene más cortes
    def sort_key(info: Dict[str, Any]) -> Tuple[int, int, int]:
        return (
            0 if info["is_localizer"] else 1,
            info["area"],
            info["num_instances"],
        )
    # Permitir selección manual por id si se provee
    if preferred_series_id and preferred_series_id in groups:
        chosen = next(s for s in series_infos if s["id"] == preferred_series_id)
        datasets = groups[preferred_series_id]
    else:
        chosen = max(series_infos, key=sort_key)
        datasets = groups[chosen["id"]]

    # Ordenar por posición en Z dentro de la serie elegida
    datasets.sort(key=z_of)

    # Extraer arrays de píxeles; limitar a la forma más común para apilar sin errores
    arrays: List[Tuple[pydicom.dataset.FileDataset, np.ndarray]] = []
    for ds in datasets:
        try:
            arr = ds.pixel_array
            arrays.append((ds, arr))
        except Exception:
            failed_reads += 1

    if not arrays:
        return None, "No se pudieron extraer los píxeles de ninguna imagen."

    # Contabilizar las formas únicas presentes (alto × ancho). Algunas series incluyen
    # miniaturas o reconstrucciones con otra resolución; se elige la forma más frecuente
    # como objetivo para construir un volumen consistente.
    shape_counts = Counter(arr.shape for _, arr in arrays)
    target_shape, _ = shape_counts.most_common(1)[0]
    filtered = [(ds, arr) for ds, arr in arrays if arr.shape == target_shape]

    if not filtered:
        return None, "No hay slices con una forma común para apilar."

    skipped_shape = len(arrays) - len(filtered)

    datasets_filtered = [ds for ds, _ in filtered]
    stack = np.stack([arr for _, arr in filtered], axis=0)  # (slices, rows, cols)

    # Spacing en orden (z, y, x) en mm
    px_attr = getattr(datasets_filtered[0], "PixelSpacing", [1, 1])  # [row_spacing, col_spacing]
    px = [float(x) for x in px_attr]
    dz = float(getattr(datasets_filtered[0], "SpacingBetweenSlices", getattr(datasets_filtered[0], "SliceThickness", 1)))
    spacing = (dz, px[0], px[1])

    # Enriquecer con etiqueta de modalidad inferida
    modality_label = _classify_series_modality(datasets_filtered[0])

    state = {
        "dir": series_dir,
        "datasets": datasets_filtered,
        "stack": stack,
        "spacing": spacing,
        "target_shape": target_shape,
        "unique_shapes": {str(k): v for k, v in shape_counts.items()},
        "num_slices_total": len(arrays) + failed_reads,
        "num_slices_loaded": len(filtered),
        "num_slices_failed_read": failed_reads,
        "num_slices_skipped_shape": skipped_shape,
        "series_overview": [{
            "description": s["description"],
            "num_instances": s["num_instances"],
            "target_shape": s["target_shape"],
            "is_localizer": s["is_localizer"],
        } for s in series_infos],
        "series_chosen": {
            "description": chosen["description"],
            "num_instances": chosen["num_instances"],
            "target_shape": chosen["target_shape"],
            "is_localizer": chosen["is_localizer"],
        },
        "series_id": chosen["id"],
        "series_modality_label": modality_label,
    }

    return state, None


def print_summary(state):
    """Muestra un resumen interpretado del volumen y explica las dimensiones.

    Incluye información de tamaño del volumen (Z, Y, X), spacing físico (dz, dy, dx),
    series detectadas y formas únicas observadas, para ayudar a diagnosticar por qué
    ciertas imágenes pudieron omitirse.
    """
    stack = state["stack"]
    spacing = state["spacing"]
    print("\nResumen de la serie cargada:")
    print(f"- Directorio: {state['dir']}")
    print(f"- Slices cargados: {state['num_slices_loaded']} de {state['num_slices_total']}")
    print(f"- Volumen (slices, filas, columnas): {stack.shape}")
    print("  Esto representa: número de cortes en eje Z, alto (Y) y ancho (X) por imagen.")
    print(f"- Spacing (dz, dy, dx) en mm: {spacing}")
    print("  dz: distancia entre cortes; dy/dx: tamaño del píxel en el plano.")
    if state.get("series_modality_label"):
        print(f"- Modalidad inferida: {state['series_modality_label']}  |  SeriesID: {state.get('series_id','N/A')}")
    if state.get("series_overview"):
        print("- Series detectadas en la carpeta:")
        for i, s in enumerate(state["series_overview"], 1):
            flag = " (SELECCIONADA)" if s["description"] == state["series_chosen"]["description"] and s["target_shape"] == state["series_chosen"]["target_shape"] else ""
            print(f"  {i}. {s['description']} | {s['num_instances']} instancias | forma objetivo {s['target_shape']} | localizer={s['is_localizer']}{flag}")
    # Listar formas detectadas para entender por qué algunas se omitieron
    if state.get("unique_shapes"):
        print("- Formas únicas detectadas (alto x ancho):")
        for shp, cnt in state["unique_shapes"].items():
            print(f"  {shp}: {cnt} archivo(s)")
    if state["num_slices_failed_read"] or state["num_slices_skipped_shape"]:
        print(
            f"- Aviso: {state['num_slices_failed_read']} fallos de lectura y {state['num_slices_skipped_shape']} con forma distinta fueron omitidos"
        )


def print_metadata(state):
    """Imprime metadatos básicos del primer slice para referencia clínica.

    Presenta campos comunes como nombre/ID de paciente, fecha de estudio, modalidad,
    tamaño de imagen y parámetros geométricos (`PixelSpacing`, `SliceThickness`).
    """
    ds0 = state["datasets"][0]
    def g(tag, default="N/A"):
        return getattr(ds0, tag, default)

    print("\nMetadatos (primer slice):")
    print(f"- Paciente: {g('PatientName', 'N/A')}  |  ID: {g('PatientID', 'N/A')}")
    print(f"- Estudio: {g('StudyDate', 'N/A')}  |  Modalidad: {g('Modality', 'N/A')}")
    print(f"- Tamaño imagen (filas x columnas): {int(g('Rows', 0))} x {int(g('Columns', 0))}")
    print(f"- PixelSpacing (dy, dx) mm: {getattr(ds0, 'PixelSpacing', ['N/A','N/A'])}")
    print(f"- SliceThickness mm: {getattr(ds0, 'SliceThickness', 'N/A')}")


def visualize_volume_3d(state):
    """Abre una visualización 3D simple (volumen) con Plotly.

    Detalles
    --------
    - Normaliza intensidades a [0, 1] para mejorar el contraste por defecto.
    - Aplica downsampling automático para mantener interactividad en equipos modestos.
    - Respeta el spacing físico aproximando las dimensiones en mm.
    """
    try:
        import plotly.graph_objects as go
    except Exception:
        print("Plotly no está instalado. Instale con: pip install plotly", file=sys.stderr)
        return

    stack = state["stack"].astype(np.float32)
    # Normalizar intensidades a [0,1]
    vmin, vmax = float(stack.min()), float(stack.max())
    if vmax > vmin:
        stack = (stack - vmin) / (vmax - vmin)

    z_dim, y_dim, x_dim = stack.shape
    # Downsampling agresivo para mantenerlo interactivo
    max_dim = 96
    step_z = max(1, int(np.ceil(z_dim / max_dim)))
    step_y = max(1, int(np.ceil(y_dim / max_dim)))
    step_x = max(1, int(np.ceil(x_dim / max_dim)))
    vol = stack[::step_z, ::step_y, ::step_x]

    dz, dy, dx = state["spacing"]  # (z,y,x)
    zz, yy, xx = np.meshgrid(
        np.arange(vol.shape[0]) * dz * step_z,
        np.arange(vol.shape[1]) * dy * step_y,
        np.arange(vol.shape[2]) * dx * step_x,
        indexing="ij",
    )

    fig = go.Figure(
        data=go.Volume(
            x=xx.ravel(),
            y=yy.ravel(),
            z=zz.ravel(),
            value=vol.ravel(),
            opacity=0.08,
            surface_count=15,
            colorscale="Gray",
        )
    )
    fig.update_layout(scene=dict(aspectmode="data"), title="Volumen DICOM (downsample)")
    print("Abriendo visualización 3D en el navegador...")
    fig.show()


def visualize_slices_2d(state):
    """Visualización 2D por capas con slider y teclas (↑/↓ o J/K).

    Características
    ---------------
    - Muestra el corte actual `stack[z]` en escala de grises con ajuste automático
      de ventana (percentiles) para un contraste agradable.
    - Respeta la geometría física usando el aspecto `dy/dx` derivado del spacing.
    - Navegación mediante slider y teclado (↑/↓ o J/K)."""
    try:
        import matplotlib.pyplot as plt
        from matplotlib.widgets import Slider
    except Exception:
        print("Matplotlib no está instalado. Instale con: pip install matplotlib", file=sys.stderr)
        return

    stack = state["stack"].astype(np.float32)
    modality_label = state.get("series_modality_label", "")

    # Normalización por percentiles para evitar que valores extremos arruinen el contraste
    p_low, p_high = np.percentile(stack, [0.5, 99.5])
    vmin = float(p_low)
    vmax = float(p_high) if p_high > p_low else float(stack.max())

    dz, dy, dx = state["spacing"]
    aspect = dy / dx if dx != 0 else 1.0

    z_dim = stack.shape[0]
    index = 0

    fig, ax = plt.subplots()
    plt.subplots_adjust(bottom=0.18)
    # Si es un labelmap (aparcamientos, segmentaciones), usar colormap discreto
    if modality_label.lower() in ("aparc", "wmparc"):
        try:
            import matplotlib
            cmap = matplotlib.cm.get_cmap("tab20", 20)
        except Exception:
            cmap = "tab20"
        im = ax.imshow(stack[index], cmap=cmap, interpolation="nearest", aspect=aspect)
    else:
        im = ax.imshow(stack[index], cmap="gray", vmin=vmin, vmax=vmax, interpolation="nearest", aspect=aspect)
    ax.set_title(f"Slice {index+1}/{z_dim}")
    ax.set_xlabel("X (px)")
    ax.set_ylabel("Y (px)")

    # Slider
    ax_slider = plt.axes([0.15, 0.06, 0.7, 0.03])
    slider = Slider(ax_slider, "Slice", 0, z_dim - 1, valinit=index, valfmt="%0.0f")

    def update_from_slider(val):
        idx = int(slider.val)
        im.set_data(stack[idx])
        ax.set_title(f"Slice {idx+1}/{z_dim}")
        fig.canvas.draw_idle()

    slider.on_changed(update_from_slider)

    # Navegación con teclado
    def on_key(event):
        nonlocal index
        if event.key in ("up", "k"):
            index = (index + 1) % z_dim
        elif event.key in ("down", "j"):
            index = (index - 1) % z_dim
        else:
            return
        slider.set_val(index)

    fig.canvas.mpl_connect("key_press_event", on_key)
    print("Abrir ventana de visualización 2D. Use el slider o ↑/↓ (J/K) para navegar.")
    plt.show()


def menu_loop(initial_dir=None):
    """Bucle del menú interactivo para cargar, resumir y visualizar datos.

    Parámetros
    ----------
    initial_dir: str | None
        Ruta opcional a una carpeta con DICOMs para cargar al iniciar.

    Flujo
    -----
    - Opción 1: solicita una ruta y carga la serie usando `load_series`.
    - Opción 2: imprime el resumen del estado cargado actual.
    - Opción 3: muestra metadatos básicos del primer slice.
    - Opción 4: abre la visualización 2D por capas.
    - Opción 5: abre la visualización 3D.
    - Opción 6: termina el programa.
    """
    state = None
    if initial_dir:
        state, err = load_series(initial_dir)
        if err:
            print(err)
            state = None
        else:
            print_summary(state)

    while True:
        print("\n=== Menú DICOM ===")
        print("1) Cargar datos (ruta de directorio)")
        print("2) Ver resumen y explicaciones")
        print("3) Ver metadatos (primer slice)")
        print("4) Visualizar 2D por capas (Matplotlib)")
        print("5) Visualizar 3D (Plotly)")
        print("6) Elegir modalidad/serie y recargar")
        print("7) Salir")
        choice = input("Seleccione una opción: ").strip()

        if choice == "1":
            path = input("Ingrese la ruta del directorio con DICOMs: ").strip()
            state, err = load_series(path)
            if err:
                print(err)
                state = None
            else:
                print_summary(state)
        elif choice == "2":
            if state is None:
                print("Primero cargue una serie (opción 1).")
            else:
                print_summary(state)
        elif choice == "3":
            if state is None:
                print("Primero cargue una serie (opción 1).")
            else:
                print_metadata(state)
        elif choice == "4":
            if state is None:
                print("Primero cargue una serie (opción 1).")
            else:
                visualize_slices_2d(state)
        elif choice == "5":
            if state is None:
                print("Primero cargue una serie (opción 1).")
            else:
                visualize_volume_3d(state)
        elif choice == "6":
            base_dir = state["dir"] if state else input("Ruta del directorio con DICOMs para listar series: ").strip()
            series_list, err = list_series_in_dir(base_dir)
            if err:
                print(err)
            else:
                print("Series disponibles:")
                for i, s in enumerate(series_list, 1):
                    print(f"  {i}) {s['modality_label']:<9} | {s['description']} | {s['num_instances']} inst | id={s['id']}")
                sel = input("Seleccione número de serie a cargar: ").strip()
                try:
                    idx = int(sel) - 1
                    chosen = series_list[idx]
                    state, err = load_series(base_dir, preferred_series_id=chosen['id'])
                    if err:
                        print(err)
                        state = None
                    else:
                        print_summary(state)
                except Exception:
                    print("Selección no válida.")
        elif choice == "7":
            print("Saliendo...")
            break
        else:
            print("Opción no válida. Intente de nuevo.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Carga y exploración básica de una serie DICOM")
    parser.add_argument(
        "--dir",
        "-d",
        default=None,
        help="Directorio que contiene la serie DICOM (opcional)",
    )
    parser.add_argument(
        "--gui",
        action="store_true",
        help="Abrir interfaz gráfica (Tkinter)",
    )
    args = parser.parse_args()
    try:
        if args.gui:
            # Cargar GUI
            def main_gui(initial_dir: Optional[str] = None):
                try:
                    import tkinter as tk
                    from tkinter import ttk, filedialog, messagebox
                except Exception as e:
                    print("No se pudo cargar Tkinter.", e, file=sys.stderr)
                    sys.exit(1)

                class BravizGUI:
                    def __init__(self, root: tk.Tk, initial_dir: Optional[str] = None):
                        self.root = root
                        self.root.title("Braviz DICOM Viewer")
                        self.series_dir: Optional[str] = initial_dir
                        self.series_list: List[Dict[str, Any]] = []
                        self.loaded_state: Optional[Dict[str, Any]] = None

                        frm = ttk.Frame(root, padding=10)
                        frm.grid(row=0, column=0, sticky="nsew")
                        root.columnconfigure(0, weight=1)
                        root.rowconfigure(0, weight=1)

                        # fila 0: selección de carpeta
                        self.dir_var = tk.StringVar(value=self.series_dir or "")
                        ttk.Label(frm, text="Carpeta DICOM:").grid(row=0, column=0, sticky="w")
                        self.dir_entry = ttk.Entry(frm, textvariable=self.dir_var, width=60)
                        self.dir_entry.grid(row=0, column=1, sticky="we", padx=5)
                        frm.columnconfigure(1, weight=1)
                        ttk.Button(frm, text="Elegir...", command=self.choose_dir).grid(row=0, column=2)
                        ttk.Button(frm, text="Listar series", command=self.refresh_series).grid(row=0, column=3, padx=5)

                        # fila 1: tabla/lista de series
                        columns = ("idx", "mod", "desc", "inst", "shape", "id")
                        self.tree = ttk.Treeview(frm, columns=columns, show="headings", height=10)
                        self.tree.heading("idx", text="#")
                        self.tree.heading("mod", text="Modalidad")
                        self.tree.heading("desc", text="Descripción")
                        self.tree.heading("inst", text="Instancias")
                        self.tree.heading("shape", text="Tamaño")
                        self.tree.heading("id", text="SeriesID")
                        self.tree.column("idx", width=40, anchor="center")
                        self.tree.column("mod", width=90, anchor="w")
                        self.tree.column("desc", width=260, anchor="w")
                        self.tree.column("inst", width=90, anchor="center")
                        self.tree.column("shape", width=120, anchor="center")
                        self.tree.column("id", width=260, anchor="w")
                        self.tree.grid(row=1, column=0, columnspan=4, sticky="nsew", pady=8)
                        frm.rowconfigure(1, weight=1)

                        # fila 2: acciones
                        ttk.Button(frm, text="Cargar serie seleccionada", command=self.load_selected).grid(row=2, column=0, pady=4, sticky="w")
                        ttk.Button(frm, text="Visualizar 2D", command=self.open_2d).grid(row=2, column=1, pady=4, sticky="w")
                        ttk.Button(frm, text="Visualizar 3D", command=self.open_3d).grid(row=2, column=2, pady=4, sticky="w")
                        ttk.Button(frm, text="Resumen", command=self.show_summary).grid(row=2, column=3, pady=4, sticky="e")

                        if self.series_dir:
                            self.refresh_series()

                    def choose_dir(self):
                        d = filedialog.askdirectory()
                        if not d:
                            return
                        self.series_dir = d
                        self.dir_var.set(d)
                        self.refresh_series()

                    def refresh_series(self):
                        if not self.series_dir or not os.path.isdir(self.series_dir):
                            messagebox.showerror("Error", "Seleccione una carpeta válida.")
                            return
                        self.tree.delete(*self.tree.get_children())
                        lst, err = list_series_in_dir(self.series_dir)
                        if err:
                            messagebox.showerror("Error", err)
                            return
                        self.series_list = lst or []
                        for i, s in enumerate(self.series_list, 1):
                            shape = s["target_shape"]
                            shape_str = f"{shape[0]}x{shape[1]}" if shape else "?"
                            self.tree.insert("", "end", values=(i, s["modality_label"], s["description"], s["num_instances"], shape_str, s["id"]))

                    def load_selected(self):
                        sel = self.tree.selection()
                        if not sel:
                            messagebox.showwarning("Atención", "Seleccione una serie en la lista.")
                            return
                        idx = self.tree.index(sel[0])
                        chosen = self.series_list[idx]
                        state, err = load_series(self.series_dir, preferred_series_id=chosen['id'])
                        if err:
                            messagebox.showerror("Error", err)
                            return
                        self.loaded_state = state
                        messagebox.showinfo("OK", f"Serie cargada: {state['series_chosen']['description']}")

                    def open_2d(self):
                        if not self.loaded_state:
                            messagebox.showwarning("Atención", "Cargue primero una serie.")
                            return
                        visualize_slices_2d(self.loaded_state)

                    def open_3d(self):
                        if not self.loaded_state:
                            messagebox.showwarning("Atención", "Cargue primero una serie.")
                            return
                        visualize_volume_3d(self.loaded_state)

                    def show_summary(self):
                        if not self.loaded_state:
                            messagebox.showwarning("Atención", "Cargue primero una serie.")
                            return
                        # Mostrar en consola y un popup corto
                        print_summary(self.loaded_state)
                        s = self.loaded_state
                        msg = f"Volumen: {s['stack'].shape}\nSpacing: {s['spacing']}\nModalidad: {s.get('series_modality_label','?')}"
                        messagebox.showinfo("Resumen", msg)

                root = tk.Tk()
                BravizGUI(root, initial_dir)
                root.geometry("960x520")
                root.mainloop()

            main_gui(args.dir)
        else:
            # CLI clásica
            menu_loop(args.dir)
    except KeyboardInterrupt:
        print("\nSaliendo...")
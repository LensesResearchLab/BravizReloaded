"""
SubjectDataService — capa de acceso a datos para Subject Overview.

Encapsula todo acceso al BravizAutoReader, tabular_data y user_data.
No tiene dependencias de Qt ni de VTK directamente: es Python puro.
La View y el Controller se comunican con los datos ÚNICAMENTE a través
de este servicio.
"""

import logging

import braviz
import braviz.readAndFilter.tabular_data as braviz_tab_data
import braviz.readAndFilter.user_data as braviz_user_data
from braviz.readAndFilter.config_file import get_config


class SubjectDataService:
    """
    Servicio de acceso a datos para Subject Overview.

    Responsabilidades:
    - Crear y encapsular BravizAutoReader
    - Proveer lista de sujetos y variables clínicas
    - Leer/escribir comentarios por sujeto
    - Proveer índices de modalidades disponibles (imágenes, TRACULA, fMRI)
    - Manejar errores de datos faltantes sin propagar excepciones a la UI
    """

    def __init__(self, config_file_path=None):
        """
        Inicializa el servicio de datos.

        Args:
            config_file_path: Ruta al archivo .cfg para configuración.
                Si es None, usa el config de la aplicación subject_overview.
        """
        self._log = logging.getLogger(__name__)

        if config_file_path is None:
            import os
            config_file_path = os.path.join(
                os.path.dirname(os.path.dirname(__file__)),
                "braviz.cfg"
            )

        self._config = get_config(config_file_path)
        self._reader = braviz.readAndFilter.BravizAutoReader()
        self._log.info("SubjectDataService inicializado")

    # ─────────────────────────────────────────────────────────────────────────
    # Acceso al reader (controlado)
    # ─────────────────────────────────────────────────────────────────────────

    def get_reader(self):
        """
        Devuelve el BravizAutoReader subyacente.
        Usar solo cuando sea estrictamente necesario (ej: QSubjectViewerWidget).
        Preferir los métodos de alto nivel de este servicio.
        """
        return self._reader

    # ─────────────────────────────────────────────────────────────────────────
    # Configuración
    # ─────────────────────────────────────────────────────────────────────────

    def get_default_subject(self):
        """Devuelve el sujeto por defecto según la configuración."""
        return self._config.get_default_subject()

    def get_default_variables(self):
        """
        Devuelve los índices de las variables por defecto configuradas.

        Returns:
            list[int]: Lista de var_idx de las variables por defecto.
                       Excluye variables que no existen en la BD.
        """
        def_vars = self._config.get_default_variables()
        var_codes = [
            braviz_tab_data.get_var_idx(name)
            for name in list(def_vars.values())
        ]
        return [idx for idx in var_codes if idx is not None]

    # ─────────────────────────────────────────────────────────────────────────
    # Sujetos y muestras
    # ─────────────────────────────────────────────────────────────────────────

    def get_subjects(self):
        """
        Devuelve la lista completa de sujetos disponibles en el proyecto.

        Returns:
            list: Lista de IDs de sujetos.
        """
        try:
            return braviz_tab_data.get_subjects()
        except Exception as e:
            self._log.exception("Error al obtener lista de sujetos: %s", e)
            return []

    def get_subject_variables(self, subject_id, var_indices):
        """
        Devuelve los valores de las variables clínicas para un sujeto.

        Args:
            subject_id: ID del sujeto.
            var_indices (list[int]): Lista de var_idx a consultar.

        Returns:
            dict: {var_idx: value} con los valores encontrados.
                  Devuelve dict vacío si hay error.
        """
        result = {}
        for var_idx in var_indices:
            try:
                value = braviz_tab_data.get_var_value(var_idx, subject_id)
                result[var_idx] = value
            except Exception as e:
                self._log.warning(
                    "No se pudo leer variable %s para sujeto %s: %s",
                    var_idx, subject_id, e
                )
                result[var_idx] = None
        return result

    # ─────────────────────────────────────────────────────────────────────────
    # Índices de modalidades
    # ─────────────────────────────────────────────────────────────────────────

    def get_available_images(self):
        """
        Devuelve el conjunto de modalidades de imagen disponibles.

        Returns:
            frozenset[str]: Nombres de modalidades (ej: 'MRI', 'FA', 'MD').
        """
        try:
            return self._reader.get("IMAGE", None, index=True)
        except Exception as e:
            self._log.warning("No se pudo obtener índice de imágenes: %s", e)
            return frozenset()

    def get_available_labels(self):
        """
        Devuelve el conjunto de mapas de etiquetas disponibles.

        Returns:
            frozenset[str]: Nombres de mapas (ej: 'APARC', 'WMPARC').
        """
        try:
            return self._reader.get("LABEL", None, index=True)
        except Exception as e:
            self._log.warning("No se pudo obtener índice de labels: %s", e)
            return frozenset()

    def get_available_fmri_paradigms(self):
        """
        Devuelve los paradigmas fMRI disponibles en el proyecto.

        Returns:
            frozenset[str]: Nombres de paradigmas (ej: 'PRECISION', 'POWERGRIP').
        """
        try:
            return self._reader.get("FMRI", None, index=True)
        except Exception as e:
            self._log.warning("No se pudo obtener paradigmas fMRI: %s", e)
            return frozenset()

    def get_tracula_index(self):
        """
        Devuelve la lista de bundles TRACULA disponibles.

        Returns:
            list[str]: Nombres de los tractos TRACULA disponibles.
                       Lista vacía si no hay datos TRACULA.
        """
        try:
            return self._reader.get("TRACULA", None, index=True)
        except Exception as e:
            self._log.warning("No se pudo obtener índice TRACULA: %s", e)
            return []

    def get_available_modalities_dict(self):
        """
        Devuelve un dict con todas las modalidades disponibles agrupadas.

        Returns:
            dict: {
                'images': frozenset,
                'labels': frozenset,
                'fmri': frozenset,
                'tracula': list
            }
        """
        return {
            'images': self.get_available_images(),
            'labels': self.get_available_labels(),
            'fmri': self.get_available_fmri_paradigms(),
            'tracula': self.get_tracula_index(),
        }

    # ─────────────────────────────────────────────────────────────────────────
    # Comentarios por sujeto
    # ─────────────────────────────────────────────────────────────────────────

    def get_comment(self, subject_id):
        """
        Devuelve el comentario guardado para un sujeto.

        Args:
            subject_id: ID del sujeto.

        Returns:
            str: Texto del comentario. Cadena vacía si no hay comentario.
        """
        try:
            return braviz_user_data.get_comment(subject_id)
        except Exception as e:
            self._log.warning(
                "Error al leer comentario del sujeto %s: %s", subject_id, e
            )
            return ""

    def save_comment(self, subject_id, text):
        """
        Guarda un comentario para un sujeto.

        Args:
            subject_id: ID del sujeto.
            text (str): Texto a guardar.

        Returns:
            bool: True si se guardó correctamente, False si hubo error.
        """
        try:
            braviz_user_data.update_comment(subject_id, text)
            return True
        except Exception as e:
            self._log.exception(
                "Error al guardar comentario del sujeto %s: %s", subject_id, e
            )
            return False

    # ─────────────────────────────────────────────────────────────────────────
    # Escenarios
    # ─────────────────────────────────────────────────────────────────────────

    def load_scenario_data(self, scenario_id):
        """
        Carga los datos de un escenario guardado.

        Args:
            scenario_id (int): ID del escenario en la BD.

        Returns:
            dict: Diccionario con el estado del escenario.
                  None si no se pudo cargar.
        """
        try:
            return braviz_user_data.get_scenario_data_dict(scenario_id)
        except Exception as e:
            self._log.exception(
                "Error al cargar escenario %s: %s", scenario_id, e
            )
            return None

    def save_scenario(self, app_name, scenario_name, description, state_dict):
        """
        Guarda un escenario en la base de datos.

        Args:
            app_name (str): Nombre de la aplicación.
            scenario_name (str): Nombre del escenario.
            description (str): Descripción del escenario.
            state_dict (dict): Diccionario de estado a guardar.

        Returns:
            int: ID del escenario creado, o None si hubo error.
        """
        try:
            scn_id = braviz_user_data.save_scenario(
                app_name,
                scenario_name=scenario_name,
                scenario_description=description,
                scenario_data=state_dict
            )
            return scn_id
        except Exception as e:
            self._log.exception(
                "Error al guardar escenario '%s': %s", scenario_name, e
            )
            return None

    # ─────────────────────────────────────────────────────────────────────────
    # Carga de datos del sujeto — imágenes, segmentaciones, tractografía
    # ─────────────────────────────────────────────────────────────────────────

    def get_image(self, subject_id, image_class, image_name, space="subject", contrast=None):
        """
        Carga un volumen de imagen para un sujeto.

        Args:
            subject_id: ID del sujeto.
            image_class (str): Clase de imagen ('IMAGE', 'FMRI', 'LABEL').
            image_name (str): Nombre de la modalidad (ej: 'MRI', 'FA').
            space (str): Sistema de coordenadas.
            contrast: Contraste para imágenes fMRI.

        Returns:
            vtkImageData o None si no existe el dato.
        """
        try:
            kwargs = {"name": image_name, "space": space}
            if contrast is not None:
                kwargs["contrast"] = contrast
            return self._reader.get(image_class, subject_id, **kwargs)
        except Exception as e:
            self._log.warning(
                "No se pudo cargar imagen %s/%s para sujeto %s: %s",
                image_class, image_name, subject_id, e
            )
            return None

    def get_model(self, subject_id, structure_name, space="subject"):
        """
        Carga el modelo 3D de una estructura (segmentación FreeSurfer).

        Args:
            subject_id: ID del sujeto.
            structure_name (str): Nombre de la estructura (ej: 'Left-Hippocampus').
            space (str): Sistema de coordenadas.

        Returns:
            vtkPolyData o None si no existe.
        """
        try:
            return self._reader.get("MODEL", subject_id, name=structure_name, space=space)
        except Exception as e:
            self._log.warning(
                "No se pudo cargar modelo '%s' para sujeto %s: %s",
                structure_name, subject_id, e
            )
            return None

    def get_fibers(self, subject_id, space="subject"):
        """
        Carga las fibras de tractografía completas para un sujeto.

        Args:
            subject_id: ID del sujeto.
            space (str): Sistema de coordenadas.

        Returns:
            vtkPolyData o None si no existen fibras.
        """
        try:
            return self._reader.get("FIBERS", subject_id, space=space)
        except Exception as e:
            self._log.warning(
                "No se pudo cargar fibras para sujeto %s: %s", subject_id, e
            )
            return None

    def get_tracula(self, subject_id, bundle_name, space="subject"):
        """
        Carga un bundle TRACULA específico para un sujeto.

        Args:
            subject_id: ID del sujeto.
            bundle_name (str): Nombre del bundle TRACULA.
            space (str): Sistema de coordenadas.

        Returns:
            vtkPolyData o None si no existe.
        """
        try:
            return self._reader.get("TRACULA", subject_id, name=bundle_name, space=space)
        except Exception as e:
            self._log.warning(
                "No se pudo cargar TRACULA '%s' para sujeto %s: %s",
                bundle_name, subject_id, e
            )
            return None

    def get_surface(self, subject_id, hemi, surface_name="pial", scalar=None, space="subject"):
        """
        Carga una superficie FreeSurfer para un sujeto.

        Args:
            subject_id: ID del sujeto.
            hemi (str): Hemisferio ('lh' o 'rh').
            surface_name (str): Nombre de la superficie (ej: 'pial', 'white').
            scalar (str): Escalar a asignar a la superficie (ej: 'curv', 'thickness').
            space (str): Sistema de coordenadas.

        Returns:
            vtkPolyData o None si no existe.
        """
        try:
            kwargs = {"hemi": hemi, "name": surface_name, "space": space}
            if scalar is not None:
                kwargs["scalars"] = scalar
            return self._reader.get("SURF", subject_id, **kwargs)
        except Exception as e:
            self._log.warning(
                "No se pudo cargar superficie %s/%s para sujeto %s: %s",
                hemi, surface_name, subject_id, e
            )
            return None

    def get_fmri_contour_image(self, subject_id, paradigm, contrast, space="subject"):
        """
        Carga el mapa fMRI para contornos.

        Args:
            subject_id: ID del sujeto.
            paradigm (str): Paradigma fMRI.
            contrast: Contraste fMRI.
            space (str): Sistema de coordenadas.

        Returns:
            vtkImageData o None.
        """
        try:
            return self._reader.get("FMRI", subject_id, name=paradigm,
                                    contrast=contrast, space=space)
        except Exception as e:
            self._log.warning(
                "No se pudo cargar fMRI %s/%s para sujeto %s: %s",
                paradigm, contrast, subject_id, e
            )
            return None

    # ─────────────────────────────────────────────────────────────────────────
    # Estructuras disponibles
    # ─────────────────────────────────────────────────────────────────────────

    def get_available_structures(self):
        """
        Devuelve el árbol de estructuras (segmentaciones FreeSurfer) disponibles.

        Returns:
            dict o list con la jerarquía de estructuras. Vacío si hay error.
        """
        try:
            return self._reader.get("MODEL", None, index=True)
        except Exception as e:
            self._log.warning("No se pudo obtener índice de estructuras: %s", e)
            return {}

    def get_scalar_metrics(self, subject_id, structure_name):
        """
        Devuelve métricas escalares de una estructura segmentada para un sujeto.

        Args:
            subject_id: ID del sujeto.
            structure_name (str): Nombre de la estructura.

        Returns:
            dict: {métrica: valor} o dict vacío si hay error.
        """
        try:
            return self._reader.get("MODEL", subject_id, name=structure_name,
                                    scalars=True)
        except Exception as e:
            self._log.warning(
                "No se pudieron obtener métricas de '%s' para sujeto %s: %s",
                structure_name, subject_id, e
            )
            return {}

    # ─────────────────────────────────────────────────────────────────────────
    # Variables clínicas — acceso de alto nivel
    # ─────────────────────────────────────────────────────────────────────────

    def get_all_variables(self):
        """
        Devuelve todas las variables clínicas disponibles en la BD.

        Returns:
            list[dict]: Lista de {idx, name, type} de cada variable.
                        Lista vacía si hay error.
        """
        try:
            return braviz_tab_data.get_variables()
        except Exception as e:
            self._log.warning("No se pudieron obtener las variables: %s", e)
            return []

    def get_var_name(self, var_idx):
        """
        Devuelve el nombre de una variable dado su índice.

        Args:
            var_idx (int): Índice de la variable.

        Returns:
            str o None si no existe.
        """
        try:
            return braviz_tab_data.get_var_name(var_idx)
        except Exception as e:
            self._log.warning("No se pudo obtener nombre de var %s: %s", var_idx, e)
            return None

    def get_var_idx(self, var_name):
        """
        Devuelve el índice de una variable dado su nombre.

        Args:
            var_name (str): Nombre de la variable.

        Returns:
            int o None si no existe.
        """
        try:
            return braviz_tab_data.get_var_idx(var_name)
        except Exception as e:
            self._log.warning("No se pudo obtener idx de '%s': %s", var_name, e)
            return None

    # ─────────────────────────────────────────────────────────────────────────
    # Utilidades de paths
    # ─────────────────────────────────────────────────────────────────────────

    def get_dynamic_data_root(self):
        """Devuelve el directorio raíz de datos dinámicos (para screenshots, etc.)."""
        return self._reader.get_dyn_data_root()

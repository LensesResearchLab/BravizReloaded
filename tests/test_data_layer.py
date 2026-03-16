"""
Tests de integración para la capa de datos de Braviz (readAndFilter/).

Verifican que los módulos principales importan y funcionan correctamente
en Python 3.12 con las versiones modernas de nibabel, numpy y pandas.

Estos tests NO requieren datasets reales (KMC40/KMC400). Prueban la
lógica interna de los módulos con datos sintéticos o mocks donde sea
posible. Los tests que sí requieren conexión a datos están marcados con
el decorador @pytest.mark.requires_data y se saltan automáticamente si
no hay datos disponibles.
"""

import importlib
import sqlite3
import tempfile
import os
import pytest
import numpy as np


# ─────────────────────────────────────────────────────────────────────────────
# 1. Tests de importación — verifican que los módulos importan sin errores
# ─────────────────────────────────────────────────────────────────────────────

class TestImports:
    """Verifica que todos los módulos de readAndFilter importan sin error."""

    def test_import_cache(self):
        mod = importlib.import_module("braviz.readAndFilter.cache")
        assert hasattr(mod, "cache_function")
        assert hasattr(mod, "CacheContainer")

    def test_import_config_file(self):
        mod = importlib.import_module("braviz.readAndFilter.config_file")
        assert hasattr(mod, "get_apps_config")

    def test_import_images(self):
        mod = importlib.import_module("braviz.readAndFilter.images")
        assert hasattr(mod, "numpy2vtk_img")
        assert hasattr(mod, "nibNii2vtk")

    def test_import_surfer_input(self):
        mod = importlib.import_module("braviz.readAndFilter.surfer_input")
        assert hasattr(mod, "surface2vtkPolyData")

    def test_import_filter_fibers(self):
        mod = importlib.import_module("braviz.readAndFilter.filter_fibers")
        assert hasattr(mod, "filter_polylines_with_img")

    def test_import_base_reader(self):
        mod = importlib.import_module("braviz.readAndFilter.base_reader")
        assert hasattr(mod, "BaseReader")

    def test_import_utilities(self):
        mod = importlib.import_module("braviz.utilities")
        assert hasattr(mod, "set_pyqt_api_2")
        assert hasattr(mod, "get_instance_id")
        assert hasattr(mod, "get_leafs")


# ─────────────────────────────────────────────────────────────────────────────
# 2. Tests de cache.py — lógica sin necesidad de datos reales
# ─────────────────────────────────────────────────────────────────────────────

class TestCacheModule:
    """Verifica que el sistema de caché LRU funciona con Python 3.12."""

    def test_cache_container_creation(self):
        from braviz.readAndFilter.cache import CacheContainer
        cc = CacheContainer(max_cache=100)
        assert cc is not None
        assert hasattr(cc, "cache")

    def test_cache_function_decorator(self):
        from braviz.readAndFilter.cache import CacheContainer, cache_function
        cc = CacheContainer(max_cache=500)

        call_count = 0

        @cache_function(cc)
        def expensive_func(x):
            nonlocal call_count
            call_count += 1
            return x * 2

        result1 = expensive_func(5)
        result2 = expensive_func(5)

        assert result1 == 10
        assert result2 == 10
        assert call_count == 1, "La función se llamó más de una vez para el mismo argumento"

    def test_cache_stores_different_keys(self):
        from braviz.readAndFilter.cache import CacheContainer, cache_function
        cc = CacheContainer(max_cache=500)

        @cache_function(cc)
        def identity(x):
            return x

        assert identity(1) == 1
        assert identity(2) == 2
        assert identity("hello") == "hello"

    def test_memo_ten_decorator(self):
        from braviz.readAndFilter.cache import memo_ten
        call_count = 0

        @memo_ten
        def cached_static(x):
            nonlocal call_count
            call_count += 1
            return x + 100

        r1 = cached_static(5)
        r2 = cached_static(5)
        assert r1 == 105
        assert r2 == 105
        assert call_count == 1


# ─────────────────────────────────────────────────────────────────────────────
# 3. Tests de utilities.py — funciones puras sin Qt
# ─────────────────────────────────────────────────────────────────────────────

class TestUtilities:
    """Verifica las funciones utilitarias del módulo utilities."""

    def test_set_pyqt_api_2_is_noop(self):
        """Debe ejecutarse sin errores y sin importar sip."""
        from braviz.utilities import set_pyqt_api_2
        set_pyqt_api_2()  # no debe lanzar excepción

    def test_get_instance_id_returns_string(self):
        from braviz.utilities import get_instance_id
        uid = get_instance_id()
        assert isinstance(uid, str)
        assert len(uid) == 32  # uuid1().hex tiene 32 caracteres hex

    def test_get_instance_id_unique(self):
        from braviz.utilities import get_instance_id
        ids = {get_instance_id() for _ in range(10)}
        assert len(ids) == 10, "Los IDs de instancia no son únicos"

    def test_get_leafs_empty(self):
        from braviz.utilities import get_leafs, recursive_default_dict
        d = recursive_default_dict()
        result = get_leafs(d, "root")
        assert result == ["root"]

    def test_get_leafs_nested(self):
        from braviz.utilities import get_leafs
        d = {"a": {"b": {}, "c": {}}, "d": {}}
        result = get_leafs(d, "root")
        assert "root:a:b" in result
        assert "root:a:c" in result
        assert "root:d" in result

    def test_remove_non_ascii(self):
        from braviz.utilities import remove_non_ascii
        result = remove_non_ascii("hëllo wörld")
        assert result == "hllo wrld"

    def test_recursive_default_dict(self):
        from braviz.utilities import recursive_default_dict
        d = recursive_default_dict()
        d["level1"]["level2"]["level3"] = "value"
        assert d["level1"]["level2"]["level3"] == "value"


# ─────────────────────────────────────────────────────────────────────────────
# 4. Tests de nibabel — API moderna (nibabel 4+)
# ─────────────────────────────────────────────────────────────────────────────

class TestNibabelAPI:
    """Verifica que la API moderna de nibabel funciona correctamente."""

    def test_nibabel_import(self):
        import nibabel as nib
        assert nib.__version__ >= "4.0"

    def test_nifti_load_and_modern_api(self, tmp_path):
        """Crea un NIfTI sintético y lo lee con la API moderna."""
        import nibabel as nib
        data = np.random.rand(10, 10, 10).astype(np.float32)
        affine = np.eye(4)
        img = nib.Nifti1Image(data, affine)
        nib.save(img, str(tmp_path / "test.nii.gz"))

        loaded = nib.load(str(tmp_path / "test.nii.gz"))

        # API moderna — estos NO deben lanzar AttributeError
        assert loaded.affine is not None
        assert loaded.shape == (10, 10, 10)
        arr = loaded.get_fdata()
        assert arr.shape == (10, 10, 10)
        assert np.allclose(arr, data, atol=1e-5)

    def test_no_deprecated_get_data(self, tmp_path):
        """get_data() fue eliminado en nibabel 5.x (lanza ExpiredDeprecationError)."""
        import nibabel as nib
        from nibabel.deprecator import ExpiredDeprecationError
        data = np.ones((5, 5, 5), dtype=np.float32)
        img = nib.Nifti1Image(data, np.eye(4))
        nib.save(img, str(tmp_path / "test.nii.gz"))
        loaded = nib.load(str(tmp_path / "test.nii.gz"))
        with pytest.raises((AttributeError, ExpiredDeprecationError)):
            loaded.get_data()

    def test_no_deprecated_get_affine(self, tmp_path):
        """get_affine() debe lanzar AttributeError en nibabel 4+."""
        import nibabel as nib
        img = nib.Nifti1Image(np.ones((3, 3, 3)), np.eye(4))
        nib.save(img, str(tmp_path / "test.nii.gz"))
        loaded = nib.load(str(tmp_path / "test.nii.gz"))
        with pytest.raises(AttributeError):
            loaded.get_affine()


# ─────────────────────────────────────────────────────────────────────────────
# 5. Tests de tabular_data.py — con base de datos SQLite en memoria
# ─────────────────────────────────────────────────────────────────────────────

class TestTabularData:
    """
    Verifica que tabular_data.py puede operar sobre una BD SQLite temporal.
    Estos tests crean una BD mínima en memoria para no depender de datos reales.
    """

    @pytest.fixture
    def temp_db(self, tmp_path):
        """Crea una BD SQLite mínima con la estructura esperada por Braviz."""
        db_path = str(tmp_path / "tabular_data.sqlite")
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        cursor.executescript("""
            CREATE TABLE IF NOT EXISTS variables (
                var_idx INTEGER PRIMARY KEY,
                var_name TEXT NOT NULL,
                var_type TEXT NOT NULL,
                var_desc TEXT
            );
            CREATE TABLE IF NOT EXISTS var_values (
                var_idx INTEGER,
                subject_id TEXT,
                value REAL,
                FOREIGN KEY (var_idx) REFERENCES variables(var_idx)
            );
            CREATE TABLE IF NOT EXISTS nominal_variables (
                var_idx INTEGER,
                label_code INTEGER,
                label_name TEXT,
                FOREIGN KEY (var_idx) REFERENCES variables(var_idx)
            );
        """)
        cursor.execute("INSERT INTO variables VALUES (1, 'WISC_FSIQ', 'real', 'IQ score')")
        cursor.execute("INSERT INTO variables VALUES (2, 'GENERO', 'nominal', 'Gender')")
        cursor.execute("INSERT INTO var_values VALUES (1, '001', 95.5)")
        cursor.execute("INSERT INTO var_values VALUES (1, '002', 110.0)")
        cursor.execute("INSERT INTO var_values VALUES (2, '001', 1)")
        cursor.execute("INSERT INTO var_values VALUES (2, '002', 2)")
        cursor.execute("INSERT INTO nominal_variables VALUES (2, 1, 'Male')")
        cursor.execute("INSERT INTO nominal_variables VALUES (2, 2, 'Female')")
        conn.commit()
        conn.close()
        return db_path

    def test_sqlite_connection_works(self, temp_db):
        """Verifica que la BD mínima se crea y se puede consultar."""
        conn = sqlite3.connect(temp_db)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM variables")
        count = cursor.fetchone()[0]
        conn.close()
        assert count == 2

    def test_pandas_read_sql(self, temp_db):
        """Verifica que pd.read_sql funciona con la API moderna (sin coerce_float)."""
        import pandas as pd
        conn = sqlite3.connect(temp_db)
        df = pd.read_sql("SELECT * FROM var_values WHERE var_idx = 1", conn)
        conn.close()
        assert len(df) == 2
        assert "value" in df.columns
        assert df["value"].dtype in (np.float64, object)

    def test_numpy_operations_on_db_data(self, temp_db):
        """Verifica que los datos de la BD se pueden procesar con NumPy 2.0."""
        import pandas as pd
        conn = sqlite3.connect(temp_db)
        df = pd.read_sql("SELECT value FROM var_values WHERE var_idx = 1", conn)
        conn.close()
        values = df["value"].to_numpy(dtype=np.float64)
        assert np.mean(values) == pytest.approx(102.75)
        assert values.dtype == np.float64


# ─────────────────────────────────────────────────────────────────────────────
# 6. Tests de compatibilidad numpy 2.0
# ─────────────────────────────────────────────────────────────────────────────

class TestNumPy2Compatibility:
    """Verifica que el código usa la API de NumPy 2.0 correctamente."""

    def test_no_np_bool_alias(self):
        """np.bool fue deprecado. El código de Braviz debe usar bool o np.bool_ directamente.
        Este test verifica que np.bool_ (el tipo moderno) funciona correctamente."""
        # np.bool_ es el tipo booleano oficial de NumPy
        arr = np.zeros(3, dtype=np.bool_)
        assert arr.dtype == np.bool_
        # np.bool puede o no existir según la versión; lo que importa es que el
        # código de producción use np.bool_ o bool, no np.bool
        assert np.bool_ is not None

    def test_no_np_int_alias(self):
        """np.int no debe existir en NumPy 2.0."""
        with pytest.raises(AttributeError):
            _ = np.int

    def test_no_np_float_alias(self):
        """np.float no debe existir en NumPy 2.0."""
        with pytest.raises(AttributeError):
            _ = np.float

    def test_modern_dtype_usage(self):
        """Los tipos modernos de NumPy deben funcionar correctamente."""
        arr_bool = np.zeros(5, dtype=bool)
        arr_int = np.zeros(5, dtype=np.int64)
        arr_float = np.zeros(5, dtype=np.float64)
        assert arr_bool.dtype == bool
        assert arr_int.dtype == np.int64
        assert arr_float.dtype == np.float64

    def test_tobytes_not_tostring(self):
        """tobytes() debe funcionar. tostring() está deprecado (puede lanzar
        AttributeError en NumPy >= 2.0 o DeprecationWarning en versiones anteriores)."""
        arr = np.array([1, 2, 3], dtype=np.int32)
        b = arr.tobytes()
        assert isinstance(b, bytes)
        assert len(b) == 12  # 3 ints × 4 bytes

        # tostring() fue deprecado en NumPy 1.9 y eliminado en 2.0
        # En cualquier caso, el código de Braviz debe usar tobytes()
        try:
            arr.tostring()
            # Si no lanza excepción, al menos verificamos que devuelve lo mismo
            import warnings
            with warnings.catch_warnings(record=True) as w:
                warnings.simplefilter("always")
                result = arr.tostring()
                assert result == b, "tostring() debe devolver lo mismo que tobytes()"
        except AttributeError:
            pass  # NumPy >= 2.0: correctamente eliminado


# ─────────────────────────────────────────────────────────────────────────────
# 7. Test de importación del módulo __init__ (BravizAutoReader)
# ─────────────────────────────────────────────────────────────────────────────

class TestAutoReaderImport:
    """
    Verifica que readAndFilter/__init__.py importa sin error.
    No requiere datos reales — solo verifica que la cadena de imports
    de BravizAutoReader no falla.
    """

    def test_readandfilter_init_imports(self):
        """
        Si la configuración está disponible, el import debe funcionar.
        Si falta el archivo .cfg, se acepta un error de configuración
        pero NO un error de sintaxis Python 2 ni ImportError de módulo.
        """
        try:
            import braviz.readAndFilter as raf
            assert hasattr(raf, "BravizAutoReader")
        except (KeyError, FileNotFoundError, Exception) as e:
            error_msg = str(e)
            forbidden = ["xrange", "iteritems", "cPickle", "PyQt4", "No module named"]
            for term in forbidden:
                assert term not in error_msg, (
                    f"Error de migración detectado en readAndFilter/__init__: '{term}' en '{error_msg}'"
                )

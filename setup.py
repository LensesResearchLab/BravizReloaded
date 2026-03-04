import os
from setuptools import setup, find_packages


def read(fname):
    path = os.path.join(os.path.dirname(__file__), fname)
    if os.path.exists(path):
        return open(path, encoding="utf-8").read()
    return ""


setup(
    name="Braviz",
    version="4.0.0",
    author="Diego Angulo",
    author_email="da.angulo39@uniandes.edu.co",
    description="A framework for interactive visual analysis of brain data",
    license="LGPLv3+",
    keywords="visual analytics brain data neuroimaging",
    url="http://imagine.uniandes.edu.co",
    packages=find_packages(exclude=["tests*", "documentos_tesis2026*"]),
    python_requires=">=3.9",
    long_description=read("README.md"),
    install_requires=[
        # Visualización 3D
        "vtk>=9.3",
        # Interfaz gráfica
        "PyQt5>=5.15",
        "PyQtWebEngine>=5.15",
        # Neuroimagen
        "nibabel>=5.0",
        # Ciencia de datos
        "numpy>=2.0",
        "scipy>=1.13",
        "pandas>=2.0",
        "matplotlib>=3.9",
        "seaborn>=0.13",
        # Mensajería inter-proceso
        "pyzmq>=27.0",
        # Monitor de memoria (caché LRU)
        "psutil>=7.0",
        # Servidor web (visualizaciones D3.js)
        "tornado>=6.0",
        # Lectura/escritura Excel
        "openpyxl>=3.1",
    ],
    extras_require={
        "spss": ["pyreadstat"],
    },
    entry_points={
        "console_scripts": [
            "braviz-subject-overview=braviz.applications.subject_overview.app:run",
        ],
    },
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Environment :: X11 Applications :: Qt",
        "Intended Audience :: Science/Research",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: GNU Lesser General Public License v3 or later (LGPLv3+)",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.12",
        "Topic :: Scientific/Engineering :: Visualization",
        "Topic :: Scientific/Engineering :: Medical Science Apps.",
    ],
)
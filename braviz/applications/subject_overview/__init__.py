"""
Paquete subject_overview — Subject Overview modular para Braviz.

Arquitectura de 3 capas:

    SubjectDataService   → acceso a datos (BravizAutoReader, SQLite)
    SubjectOverviewController → lógica de negocio (cambio de sujeto, escenarios, ZMQ)
    SubjectOverviewView  → interfaz gráfica pura (PyQt5 + VTK)

Punto de entrada:
    from braviz.applications.subject_overview.app import run
    run()

El monolito original se conserva en:
    braviz/applications/subject_overview.py  (referencia, no usar en código nuevo)
"""

from .data_service import SubjectDataService
from .controller import SubjectOverviewController
from .view import SubjectOverviewView
from .app import create_app, run

__all__ = [
    "SubjectDataService",
    "SubjectOverviewController",
    "SubjectOverviewView",
    "create_app",
    "run",
]

"""Plugin de pytest: pasa las pruebas del original con el port puesto, sin tocar pruebas/conftest.py.

    PYTEST_ADDOPTS="-p macos.plugin_pruebas" python herramientas/probar_rapido.py ...

Se salta las que comprueban cosas que solo existen en Windows. Están en pruebas_de_windows.json, cada una con su porqué.
"""
import json
import os
import sys

import pytest

import macos

macos.instalar()

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pruebas_de_windows.json"), encoding="utf-8") as f:
    DE_WINDOWS = json.load(f)


def pytest_collection_modifyitems(items):
    if sys.platform != "darwin":
        return
    for item in items:
        motivo = DE_WINDOWS.get(item.nodeid.split("[")[0])
        if motivo:
            item.add_marker(pytest.mark.skip(reason="Solo para Windows: " + motivo))

"""Abre los programas del juego en el Mac con el port puesto.

    python -m macos                el juego
    python -m macos editor         el editor de mods
    python -m macos panel          el panel del servidor
    python -m macos comprobar      nada: comprueba que no falta nada (macos/comprobar.py)

En la aplicación, macos/lanzador.c ejecuta este mismo archivo.
"""
import os
import sys

PROGRAMAS = {"juego": "main", "editor": "editor_mods", "panel": "servidor_panel", "comprobar": "macos.comprobar"}


def abrir():
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if raiz not in sys.path:
        sys.path.insert(0, raiz)
    import importlib
    import macos
    programa = PROGRAMAS[sys.argv.pop(1) if len(sys.argv) > 1 and sys.argv[1] in PROGRAMAS else "juego"]
    from macos import aplicacion, enganche
    if enganche.es_aplicacion() and not aplicacion.preparar():
        return 1
    macos.instalar()
    return importlib.import_module(programa).main()


if __name__ == "__main__":
    sys.exit(abrir())

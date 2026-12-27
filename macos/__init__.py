"""Puerto Bravo para Mac: lo que hace falta para jugar en macOS con VoiceOver, aparte del juego original.

No se cambia ningún archivo del original: macos.instalar() prepara el juego y hay que llamarla antes de importar nada de
`juego`. Cómo funciona, en macos/enganche.py; cómo se une con lo nuevo del original, en macos/sincronizar.py. Para jugar,
`python -m macos` o el archivo jugar.command.
"""
import json
import os
import sys

REPOSITORIO = "CatalystForChaos/PuertoBravo"               # donde se publica esta edición: sus versiones y sus incidencias
# La clave con la que se aceptan sus versiones. La privada no está en el repositorio: macos/publicar.py dice dónde.
CLAVE_PUBLICA = "542825bd8c9eb687e8cacc58412d40b625d2c69b53a4a2aca883d19c8a2be8c2"
_preparado = False


def ficha():
    """De qué versión publicada del original parte esta copia y cuántas veces la hemos publicado con cambios nuestros."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "original.json"), encoding="utf-8") as f:
        return json.load(f)


def version():
    """La versión de esta edición: la del original y, si la hemos vuelto a publicar, nuestra revisión detrás, como 1.8.10.1."""
    d = ficha()
    if not d.get("revision"):
        return d["version"]
    partes = d["version"].split(".")
    return ".".join(partes + ["0"] * (3 - len(partes)) + [str(d["revision"])])


def preparar():
    """Carga los módulos del port, que apuntan lo que sustituyen. Todavía no cambia nada."""
    global _preparado
    if not _preparado:
        os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
        from . import actualizar, aplicacion, dialogo, ia_local, sistema, sonido, teclas, textos, voz          # noqa: F401
        _preparado = True


def instalar():
    """Deja el juego listo para el Mac. En otro sistema no hace nada."""
    if sys.platform != "darwin":
        return
    from . import enganche, sistema
    preparar()
    sistema.poner_idioma()
    sistema.poner_abrir()
    os.environ["SDL_AUDIODRIVER"] = "dummy"            # el juego no usa el sonido de SDL, y abrirlo a la vez que Core Audio estorba
    enganche.activar()

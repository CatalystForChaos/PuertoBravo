"""El modelo de inteligencia artificial que se ejecuta en el propio ordenador, con el programa de llama.cpp para Mac.

Es la misma versión que usa el juego en Windows, de la misma página. Los modelos y todo lo demás son los del juego."""
import os
import platform
import shutil
import subprocess
import sys
import tarfile

from .enganche import envuelve, sustituye

VERSION = "b12383"
PROGRAMAS = {
    "arm64": {"archivo": "llama-b12383-bin-macos-arm64.tar.gz", "tamano": 16923124,
              "sha256": "ef4758c83e3075f7aa4dd159c6d154712c89c6e009386910e8bc8c4e7e35558c"},
    "x86_64": {"archivo": "llama-b12383-bin-macos-x64.tar.gz", "tamano": 12669804,
               "sha256": "2aaf514be8f996248dfa63d1d3ac854bbca16fe0eed29315cbc4d2a244b6654d"},
}
DIRECCION = "https://github.com/ggml-org/llama.cpp/releases/download/" + VERSION + "/"
# Espera a que termine el juego o el modelo, lo que pase antes. Si es el juego, sea como sea, cierra el modelo: macOS no lo
# hace solo. Si es el modelo, no hay nada que cerrar: su número puede ser ya de otro programa.
VIGIA = """
import os, select, sys
juego, modelo = int(sys.argv[1]), int(sys.argv[2])
cola = select.kqueue()

def esperar_a(pid):
    cola.control([select.kevent(pid, select.KQ_FILTER_PROC, select.KQ_EV_ADD, select.KQ_NOTE_EXIT)], 0)
try:
    esperar_a(modelo)
    try:
        esperar_a(juego)
        acabado = cola.control([], 1)[0].ident
    except ProcessLookupError:
        acabado = juego
    if acabado == juego:
        os.kill(modelo, 15)
except ProcessLookupError:
    pass
"""


@sustituye("juego.ia", "_archivos_locales")
def _archivos_locales():
    """El programa llama-server y el modelo más pequeño que haya en data/ia_local."""
    from juego import ia
    programa, modelos = "", []
    for base, _, nombres in os.walk(ia.carpeta_local()):
        for n in nombres:
            if n == "llama-server":
                programa = os.path.join(base, n)
            elif n.lower().endswith(".gguf"):
                modelos.append(os.path.join(base, n))
    return programa, min(modelos, key=os.path.getsize, default="")


@envuelve("juego.ia", "instalar_local")
def instalar_local(original, clave_modelo, progreso=None, cancelado=None, decir=None, abrir=None):
    """Antes de que el juego baje el modelo se pone aquí el programa, que para el Mac viene en otro formato."""
    from juego import ia
    from juego.i18n import tr
    if not _archivos_locales()[0]:
        ia.parar_local()
        if decir:
            decir(tr("Descargando el programa, 25 megas."))
        os.makedirs(ia.carpeta_local(), exist_ok=True)
        p = PROGRAMAS["arm64" if platform.machine() == "arm64" else "x86_64"]
        paquete = os.path.join(ia.carpeta_local(), p["archivo"])
        ia._bajar(DIRECCION + p["archivo"], paquete, p["tamano"], p["sha256"], None, cancelado, abrir)
        carpeta = os.path.join(ia.carpeta_local(), "programa")
        shutil.rmtree(carpeta, ignore_errors=True)
        with tarfile.open(paquete) as t:
            t.extractall(carpeta, filter="data")                  # ningún archivo puede salirse de su carpeta
        os.remove(paquete)
    return original(clave_modelo, progreso, cancelado, decir, abrir)


@sustituye("juego.ia", "_atar_al_juego")
def _atar_al_juego(proceso):
    """Aunque el juego se cierre mal, el modelo no se queda abierto gastando memoria."""
    orden = [sys.executable, "-I", "-c", VIGIA, str(os.getpid()), str(proceso.pid)]
    try:
        subprocess.Popen(orden, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        return True
    except OSError:
        return False

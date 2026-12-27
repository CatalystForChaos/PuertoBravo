"""Lo que el juego le pide a Windows y en el Mac se hace de otra manera: abrir carpetas y páginas, el idioma, la memoria del
equipo, que no haya dos juegos abiertos y que el registro no diga quién juega."""
import fcntl
import locale
import os
import platform
import re
import subprocess
import sys

from .enganche import envuelve, sustituye

_unico = None                    # el archivo bloqueado mientras el juego está abierto


def _ordenar(*orden):
    """Ejecuta una orden de macOS y devuelve lo que escribe. OSError si falla o tarda demasiado."""
    try:
        r = subprocess.run(orden, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
    except subprocess.TimeoutExpired as e:
        raise OSError(f"{orden[0]} no contesta") from e
    if r.returncode:
        raise OSError(r.returncode, r.stderr.decode("utf-8", "replace").strip() or orden[0])
    return r.stdout.decode("utf-8", "replace")


def abrir(destino):
    """Abre una carpeta, un documento o una página web con su programa de siempre."""
    _ordenar("/usr/bin/open", os.fspath(destino))


def poner_abrir():
    """El juego abre las carpetas, los manuales y las páginas con os.startfile, que solo existe en Windows."""
    if not hasattr(os, "startfile"):
        os.startfile = abrir


def poner_idioma(preferidos=None):
    """Fuera de Windows, el juego sabe el idioma por LANG. Abierto desde el Finder no hay LANG, y en Terminal puede no ser el
    del Mac: se pone el primero de la lista de idiomas de los ajustes del sistema."""
    if preferidos is None:
        from Foundation import NSLocale
        preferidos = NSLocale.preferredLanguages()
    if not preferidos:
        return
    idioma, *resto = str(preferidos[0]).split("-")               # «de-DE», «zh-Hans-CN», «es-419»
    region = next((p for p in resto if len(p) == 2 and p.isupper()), "")
    for nombre in ("LC_ALL", "LC_CTYPE"):
        os.environ.pop(nombre, None)
    os.environ["LANG"] = idioma + ("_" + region if region else "") + ".UTF-8"
    try:
        locale.setlocale(locale.LC_CTYPE, "")
    except locale.Error:
        locale.setlocale(locale.LC_CTYPE, "C")                    # macOS no tiene esa combinación: sin otra puesta, el juego lee LANG


@envuelve("juego.procesador", "moderno")
def moderno(original, ins=None):
    """El juego lo pregunta a Windows y, sin respuesta, cree que el procesador es antiguo y no usa el sonido envolvente.
    Cualquier Mac que pueda con esta versión de Python tiene lo que se pide."""
    return original(ins) if ins is not None else True


@sustituye("juego.procesador", "memoria")
def memoria():
    """(gigas en total, gigas libres). Libre es lo que macOS puede dar sin cerrar nada: lo vacío y lo que guarda por si acaso."""
    try:
        total = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
        texto = _ordenar("/usr/bin/vm_stat")
        pagina = int(re.search(r"page size of (\d+)", texto).group(1))
        libres = sum(int(n) for n in re.findall(r"^Pages (?:free|inactive|speculative|purgeable):\s+(\d+)", texto, re.M))
        return total / 2 ** 30, libres * pagina / 2 ** 30
    except (OSError, ValueError, AttributeError):
        return None, None


@sustituye("juego.registro", "_memoria")
def memoria_en_texto():
    from juego.i18n import tr
    total, libres = memoria()
    if total is None:
        return "desconocida"
    return tr('{v:.1f} GB en total, {v2:.1f} GB libres').format(v=total, v2=libres)


@envuelve("juego.registro", "_preparar_filtro")
def _preparar_filtro(original):
    """Tampoco en el Mac llegan al registro el usuario, el nombre del ordenador ni sus carpetas temporales."""
    original()
    from juego import registro
    temporal = os.environ.get("TMPDIR", "").rstrip("/")
    if len(temporal) > 3:
        registro._rutas_ocultas.append((temporal, "<tmpdir>"))
        registro._rutas_ocultas.sort(key=lambda par: len(par[0]), reverse=True)
    for nombre in (os.environ.get("USER"), os.environ.get("LOGNAME"), platform.node().split(".")[0]):
        if nombre and len(nombre) >= 3:
            registro._ocultos.add(nombre)


@sustituye("juego.informe_fallo", "copiar_ruta")
def copiar_ruta(ruta):
    from juego import portapapeles
    return portapapeles.copiar(ruta)


@sustituye("juego.informe_fallo", "mostrar_en_carpeta")
def mostrar_en_carpeta(ruta):
    """Abre el Finder con ese archivo elegido, para que no se adjunte otro de antes. Devuelve si se ha podido."""
    try:
        _ordenar("/usr/bin/open", "-R", os.path.abspath(ruta))
        return True
    except OSError:
        return False


@sustituye("main", "ya_abierto")
def ya_abierto():
    """¿Hay otro Puerto Bravo abierto? Con un archivo que macOS suelta solo cuando el juego se cierra, aunque se cierre mal."""
    global _unico
    from juego import enlinea, rutas
    if enlinea.varias_instancias():
        return False
    archivo = open(os.path.join(rutas.carpeta_data("config"), "abierto.lock"), "w")
    try:
        fcntl.flock(archivo, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        archivo.close()
        from . import dialogo
        from juego.i18n import tr
        dialogo.avisar("Puerto Bravo", tr("Puerto Bravo ya está abierto. Solo se puede abrir una vez."))
        return True
    _unico = archivo
    return False


@sustituye("juego.app", "al_frente")
def al_frente(modo="delante"):
    """La ventana del juego, delante; con «avisar», sin quitar el foco a lo que se esté escribiendo: salta el icono del Dock."""
    import AppKit
    app = AppKit.NSApp()
    if app is None:
        return
    if modo == "avisar":
        app.requestUserAttention_(AppKit.NSInformationalRequest)
        return
    app.activateIgnoringOtherApps_(True)
    ventana = next((v for v in app.windows() if v.isVisible()), None)
    if ventana is not None:
        ventana.makeKeyAndOrderFront_(None)


@envuelve("juego.app", "App._dibujar")
def _dibujar(original, self, forzar=None):
    """La primera vez que se pinta, la ventana se pone delante: si se queda detrás, VoiceOver no la lee y las teclas no le llegan.
    Si se abre tras actualizar, de eso se ocupa el juego, según lo elegido en Opciones. Con SDL_MAC_BACKGROUND_APP=1, para las
    pruebas, se queda donde está."""
    original(self, forzar)
    if self.pantalla is not None and not getattr(self, "_ya_delante", False):
        self._ya_delante = True
        if os.environ.get("SDL_MAC_BACKGROUND_APP") != "1" and not {"--tras-actualizar", "--actualizacion-fallida"} & set(sys.argv):
            from juego import app
            app.al_frente()


@envuelve("juego.vozgen", "capacidades")
def capacidades(original):
    """AVX2, FMA y F16C son de los procesadores de Intel. En un chip de Apple no se piden: el motor lleva otro código."""
    from juego import vozgen
    return dict.fromkeys(vozgen.NECESARIAS) if platform.machine() == "arm64" else original()


@envuelve("juego.vozgen", "orden_prueba")
def orden_prueba(original):
    """El proceso que prueba el motor de voz también tiene que abrirse con el port puesto."""
    if getattr(sys, "frozen", False):
        return original()
    return [sys.executable, "-m", "macos", *original()[2:]]             # lo que va detrás de «python main.py»


@sustituye("editor.ventana", "VentanaEditor.probar")
def probar_en_el_juego(self):
    """El botón del editor que abre el juego con el mod: con el port puesto."""
    from editor.accesibilidad.dialogos import mostrar_error
    from juego import rutas
    from juego.i18n import tr
    if not self.guardar() or not self.comprobar():
        return
    try:
        subprocess.Popen([sys.executable] if getattr(sys, "frozen", False) else [sys.executable, "-m", "macos"], cwd=rutas.base())
    except OSError as e:
        mostrar_error(self, tr('No se pudo abrir el juego.\n{e}').format(e=e))

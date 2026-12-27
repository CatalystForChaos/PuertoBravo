"""Puerto Bravo como aplicación del Mac: dónde está cada cosa y cómo se pone al día lo de quien juega.

La aplicación (macos/compilar.py) lleva dentro el programa y los datos de su versión, y nunca se cambia a sí misma. El juego
escribe junto a sus datos: las partidas, las opciones, los mods, los componentes. Por eso trabaja con una copia que está en la
biblioteca de quien juega, ~/Library/Application Support/Puerto Bravo. Cambiar la aplicación por otra, a mano o desde el
propio juego, no borra nada de eso: la primera vez que se abre una versión distinta trae a la copia lo que esa versión lleva
de serie, con las mismas reglas que el instalador de Windows (juego/actualizador.py).

La copia no ocupa el doble: en el disco de un Mac comparte con la aplicación todo lo que no ha cambiado (clonefile).
"""
import ctypes
import json
import os
import shutil

from . import ficha
from .enganche import al_cargar

NOMBRE = "Puerto Bravo"
PROGRAMA = f"{NOMBRE}.app/Contents/MacOS/{NOMBRE}"          # dentro del ZIP que se publica
NOTA = "version_mac.txt"                                    # en data: de qué versión del juego son los datos de serie
CONSERVAR_MUSICA = "conservar_musica"                       # en data/actualizacion: la deja quien instala si así se ha elegido
_libc = ctypes.CDLL(None, use_errno=True)


def recursos():
    """Lo que lleva dentro la aplicación: programa, python, data y licencias."""
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def paquete():
    """La aplicación entera, esté donde esté y se llame como se llame."""
    return os.path.dirname(os.path.dirname(recursos()))


def carpeta():
    """La carpeta de quien juega. Dentro está data, como al lado del programa en Windows."""
    return os.path.join(os.path.expanduser("~/Library/Application Support"), NOMBRE)


@al_cargar("juego.rutas", "base", solo_app=True)
def mover_data(rutas):
    """El juego busca data al lado de su programa, y sus rutas quedan hechas al cargar el módulo: se cambian todas."""
    antes = rutas.base()
    rutas.base = carpeta
    for nombre, valor in list(vars(rutas).items()):
        if isinstance(valor, str) and valor.startswith(antes + os.sep):
            setattr(rutas, nombre, carpeta() + valor[len(antes):])


# ------------------------------------------------------------------ si está donde se puede actualizar
def problema_de_sitio():
    """Por qué no se puede cambiar la aplicación por otra donde está ahora, o cadena vacía si se puede."""
    from juego.i18n import tr
    app = paquete()
    if "/AppTranslocation/" in app:
        return tr("macOS ha abierto Puerto Bravo desde un sitio provisional. Muévelo a la carpeta Aplicaciones y ábrelo desde ahí.")
    if not (os.access(app, os.W_OK) and os.access(os.path.dirname(app), os.W_OK)):
        return tr("No tienes permiso para cambiar Puerto Bravo en la carpeta donde está. Muévelo a la carpeta Aplicaciones, o a la "
                  "carpeta Aplicaciones de tu carpeta personal, y vuelve a intentarlo.")
    return ""


# ------------------------------------------------------------------ los datos de serie
def clonar(origen, destino):
    """Copia un archivo sin gastar disco, si el disco sabe. Lo que hubiera en el destino desaparece."""
    try:
        os.unlink(destino)
    except FileNotFoundError:
        pass
    if _libc.clonefile(os.fsencode(origen), os.fsencode(destino), 0):
        shutil.copy2(origen, destino)


def _clonar_arbol(origen, destino, saltar=lambda rel: False):
    for base, _, nombres in os.walk(origen):
        rel = os.path.relpath(base, origen)
        os.makedirs(os.path.join(destino, rel), exist_ok=True)
        for n in nombres:
            if not saltar(os.path.normpath(os.path.join(rel, n))):
                clonar(os.path.join(base, n), os.path.join(destino, rel, n))


def _leer(ruta):
    try:
        with open(ruta, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def de_componentes_mas_nuevos(de_serie, data):
    """Los archivos, relativos a data, de los componentes que se instalaron aparte y son más nuevos que los de esta versión."""
    suyos, trae = _leer(os.path.join(data, "componentes.json")), _leer(os.path.join(de_serie, "componentes_de_serie.json")).get("de_serie") or {}
    r = set()
    for cid, numero in (suyos.get("instalados") or {}).items():
        if numero > trae.get(cid, 0):
            r.update(os.path.normpath(a[len("data/"):]) for a in (suyos.get("archivos") or {}).get(cid, ()) if a.startswith("data/"))
    return r


def poner_datos(de_serie, data):
    """Todo lo de serie menos los mods. Las partidas, las opciones y lo demás de quien juega no vienen en la aplicación, así que
    no hay nada que las pise. data/datos se hace nueva, como en Windows, para que no quede nada de una versión anterior.

    Las voces vienen en datos/voces_puente, y es el juego quien las coloca historia a historia (juego/voces.py): de las historias
    con voces más nuevas, puestas por un componente, no se trae ninguna."""
    respetar = de_componentes_mas_nuevos(de_serie, data)
    con_voces = {a.split(os.sep)[1] for a in respetar if a.startswith("voces" + os.sep)}
    con_su_musica = os.path.exists(os.path.join(data, "actualizacion", CONSERVAR_MUSICA))

    def saltar(rel):
        partes = rel.split(os.sep)
        return (rel in respetar or partes[0] == "mods" or (partes[:2] == ["datos", "voces_puente"] and partes[2] in con_voces)
                or (con_su_musica and partes[0] in ("musica", "radio") and os.path.exists(os.path.join(data, rel))))
    shutil.rmtree(os.path.join(data, "datos"), ignore_errors=True)
    _clonar_arbol(de_serie, data, saltar)


def poner_mods(de_serie, data):
    """Un mod de serie que hayas cambiado o desactivado se queda como está: lo decide el propio juego (actualizador.plan_mods)."""
    from juego import actualizador
    trabajo = os.path.join(data, "actualizacion", "mods")
    shutil.rmtree(trabajo, ignore_errors=True)
    nuevos = os.path.join(trabajo, "nueva", "data", "mods")
    _clonar_arbol(os.path.join(de_serie, "mods"), nuevos)
    respetar, registro = actualizador.plan_mods(os.path.join(trabajo, "nueva"), os.path.dirname(data))
    os.makedirs(os.path.join(data, "mods"), exist_ok=True)
    for n in os.listdir(nuevos):
        if n not in respetar:
            os.replace(os.path.join(nuevos, n), os.path.join(data, "mods", n))
    os.replace(registro, os.path.join(data, actualizador.REGISTRO_MODS))
    shutil.rmtree(trabajo, ignore_errors=True)


def al_dia(data):
    try:
        with open(os.path.join(data, NOTA), encoding="utf-8") as f:
            return f.read().strip() == ficha()["version"]
    except OSError:
        return False


def preparar():
    """Lo primero al abrir la aplicación, antes de cargar nada del juego. Devuelve si se puede seguir.

    La nota se escribe al final: si se corta a medias, la próxima vez se hace otra vez desde el principio."""
    from . import dialogo, instalar, textos
    de_serie, data = os.path.join(recursos(), "data"), os.path.join(carpeta(), "data")
    pendiente = not al_dia(data)
    try:
        if pendiente:
            os.makedirs(data, exist_ok=True)
            poner_datos(de_serie, data)
        instalar()
        if pendiente:
            poner_mods(de_serie, data)
            with open(os.path.join(data, NOTA), "w", encoding="utf-8") as f:
                f.write(ficha()["version"] + "\n")
        return True
    except OSError as e:
        dialogo.avisar(NOMBRE, textos.del_sistema("No se han podido preparar los datos del juego. Comprueba que hay sitio en el disco, unos 3 gigas, y vuelve a abrirlo.")
                       + f"\n{e.strerror or type(e).__name__}")
        return False

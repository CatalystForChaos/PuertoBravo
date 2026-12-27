"""Las actualizaciones en el Mac: el juego, desde las publicaciones de esta edición; los componentes, desde donde siempre.

El original busca las dos cosas en el mismo sitio y con la misma clave. Aquí las versiones salen solo de la última publicación
de este repositorio en GitHub, firmadas con nuestra clave: las de Windows no se miran. Los componentes y la lista de la
comunidad no se tocan: siguen con las direcciones y la clave del original, y con lo que se haya elegido en Opciones.

Todo lo que se oye es del juego (juego/menus_actualizar.py). Lo que cambia es cómo se instala: se pone la aplicación nueva en el
lugar de la que hay, con el juego cerrado. Al actualizar solo con lo que cambia, el resto de la aplicación nueva se saca de la
que ya está, comprobado archivo a archivo. Los datos los pone al día la versión nueva al abrirse (macos/aplicacion.py).
"""
import os
import platform
import shlex
import subprocess

from . import CLAVE_PUBLICA, REPOSITORIO, aplicacion, version
from .enganche import al_cargar, envuelve, pon, sustituye

PAGINA = f"https://github.com/{REPOSITORIO}"
PUBLICADA = PAGINA + "/releases/latest"

pon("juego.actualizador", "URL_GITHUB", PUBLICADA + "/download/version.json")
pon("juego.actualizador", "PAGINA_DESCARGAS", PUBLICADA)
# Los fallos del Mac se cuentan aquí: el autor del original solo lleva la edición de Windows.
for _modulo, _nombre in (("juego", "FALLOS"), ("juego.informe_fallo", "DONDE_ENVIAR"), ("juego.menus_registro", "DONDE_ENVIAR")):
    pon(_modulo, _nombre, PAGINA + "/issues")


# ------------------------------------------------------------------ buscar
@al_cargar("juego.menus_actualizar", "opciones")
def decir_nuestra_version(menus_actualizar):
    """En el menú de actualizaciones, la versión instalada es la de esta edición. En todo lo demás sigue siendo la del juego."""
    menus_actualizar.VERSION = version()


@envuelve("juego.actualizador", "comprobar")
def comprobar(original, fuente="servidor", url_personalizada="", abrir=None, claves=None, version_actual=None):
    """El juego busca sin decir claves, y eso va siempre a nuestra publicación. Con claves pregunta una prueba: manda lo que pide."""
    if claves is not None:
        return original(fuente, url_personalizada, abrir, claves, version_actual)
    return original("github", "", abrir, (CLAVE_PUBLICA,), version_actual or version())


@envuelve("juego.actualizador", "_info")
def _info(original, m, *resto, **mas):
    """Una versión que pide un macOS más nuevo que el de este Mac no se ofrece: se dice por qué."""
    from juego import actualizador as A
    from juego.i18n import tr
    pide = str(m.get("macos") or "0")
    if A.version_valida(pide) and A.clave_version(pide) > A.clave_version(platform.mac_ver()[0] or "0"):
        raise A.ErrorActualizacion(tr("Hay una versión nueva, la {version}, pero necesita macOS {macos} o posterior.").format(version=m.get("version"), macos=pide))
    return original(m, *resto, **mas)


@envuelve("juego.actualizador", "notas_en_mi_idioma")
def notas_en_mi_idioma(original, m):
    """Delante de las novedades del juego, lo que cambia solo en esta edición (macos/novedades.json)."""
    from juego import i18n
    nuestras = m.get("novedades_mac") if isinstance(m.get("novedades_mac"), dict) else {}
    nuestra = nuestras.get(i18n.actual()) or nuestras.get("en")
    return "\n".join(x for x in (i18n.tr("Cambios en la edición para Mac:") + " " + nuestra if nuestra else "", original(m)) if x)


@envuelve("juego.menus_actualizar", "buscar")
def buscar(original, app, al_no_haber=None):
    """Mientras busca dice dónde, y para las versiones es siempre GitHub. La fuente elegida se queda como estaba."""
    elegida = app.cfg["act_fuente"]
    app.cfg.v["act_fuente"] = "github"
    try:
        return original(app, al_no_haber)
    finally:
        app.cfg.v["act_fuente"] = elegida


@envuelve("juego.opciones_serie", "marcar")
def marcar(original, app, o, clave):
    """«Actualizar desde» solo vale aquí para los componentes, y así se dice."""
    from juego import menus_actualizar
    from juego.i18n import tr
    if clave == "act_fuente" and not getattr(o, "_marcada_serie", False):
        o._texto = lambda: tr("Actualizar desde, para los componentes: {v}").format(v=menus_actualizar.TEXTO_FUENTE[app.cfg["act_fuente"]])
        o.ayuda = tr("Con las flechas izquierda y derecha eliges de dónde se buscan los componentes: el servidor del juego, GitHub, las dos o una dirección "
                     "que escribas tú. Son las fuentes del juego original, y solo se instala lo que firma quien lo publica. El juego, en el Mac, se "
                     "actualiza siempre desde la página de GitHub de esta edición.")
    return original(app, o, clave)


@sustituye("juego.menus_actualizar", "a_mano")
def a_mano(app):
    """Los pasos para cambiar la aplicación a mano, cuando desde el juego no hay manera."""
    from juego import actualizador as A
    from juego.i18n import tr
    from juego.menus import Menu, Opcion

    def abrir(destino, dicho):
        def hacer():
            try:
                os.startfile(destino)
                app.decir(dicho, True)
            except OSError:
                app.son("error")
                app.decir(tr("No se ha podido abrir. Está en {destino}").format(destino=destino), True)
        return hacer
    pasos = (
        tr("Uno. Abre la página de descargas con la opción de abajo y descarga el archivo ZIP de la última versión: su nombre empieza por PuertoBravo-Mac"),
        tr("Dos. Cierra el juego"),
        tr("Tres. Abre el ZIP y mueve la aplicación Puerto Bravo que trae a la carpeta Aplicaciones. Cuando el Finder pregunte, elige reemplazar la que hay. "
           "No se pierde nada: tus partidas, tus opciones, tu música y tus mods están en otra carpeta"),
        tr("Cuatro. Abre el juego. Si macOS no deja abrirlo, ve a Ajustes del Sistema, Privacidad y seguridad, y elige Abrir igualmente. En Opciones, "
           "Actualizaciones, la primera línea dice la versión instalada: tiene que ser la nueva"))
    ops = [Opcion(p, ayuda=tr("Un paso para actualizar a mano. Con flecha abajo pasas al siguiente.")) for p in pasos]
    ops += [Opcion(tr("Abrir la página de descargas en el navegador"), abrir(A.PAGINA_DESCARGAS, tr("Se abre la página de descargas en tu navegador. El juego sigue aquí.")),
                   ayuda=tr("Abre en tu navegador la página donde está el ZIP de cada versión. El juego sigue abierto.")),
            Opcion(tr("Abrir la carpeta del juego"), abrir(A.carpeta_programa(), tr("Se abre en el Finder la carpeta con tus partidas, tus opciones y tus mods.")),
                   ayuda=tr("La carpeta con tus partidas, tus opciones y tus mods. Para actualizar no hace falta tocarla.")),
            Opcion(tr("Volver"), lambda: app.cerrar(m))]
    m = Menu(app, tr("Actualizar a mano. Son cuatro pasos: recórrelos con las flechas"), ops)
    app.abrir(m)


# ------------------------------------------------------------------ preparar la aplicación nueva
pon("juego.actualizador", "EJECUTABLE", aplicacion.PROGRAMA, solo_app=True)


@sustituye("juego.actualizador", "carpeta_programa", solo_app=True)
def carpeta_programa():
    """Para el juego, su carpeta es donde está data. La aplicación está aparte (aplicacion.paquete)."""
    return aplicacion.carpeta()


@envuelve("juego.actualizador", "problema_para_descargar", solo_app=True)
def problema_para_descargar(original, *args, **kw):
    return aplicacion.problema_de_sitio() or original(*args, **kw)


@sustituye("juego.actualizador", "problemas_para_instalar", solo_app=True)
def problemas_para_instalar(nueva, programa=None, libre=None, tareas=None, servidores=None, copias=None):
    """Cambiar una aplicación por otra no gasta disco y macOS deja hacerlo: solo puede faltar permiso."""
    problema = aplicacion.problema_de_sitio()
    return [problema] if problema else []


@envuelve("juego.actualizador", "extraer", solo_app=True)
def extraer(original, ruta_zip, carpeta):
    """El original no guarda los permisos, y sin el de ejecución macOS no abre el programa."""
    raiz = original(ruta_zip, carpeta)
    os.chmod(os.path.join(raiz, *aplicacion.PROGRAMA.split("/")), 0o755)
    return raiz


@sustituye("juego.actualizacion_cambios", "zona", solo_app=True)
def zona(rel):
    """Toda la aplicación se rehace entera en la carpeta de la versión nueva: lo que no viaja, copiado de la que hay."""
    return "reflejada"


@sustituye("juego.actualizacion_cambios", "ruta_instalada", solo_app=True)
def ruta_instalada(rel, programa):
    return os.path.join(aplicacion.paquete(), *rel.split("/")[1:])


@sustituye("juego.actualizacion_cambios", "_copiar", solo_app=True)
def _copiar(origen, destino):
    from juego import actualizador as A
    from juego.i18n import tr
    try:
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        aplicacion.clonar(origen, destino)
    except OSError as e:
        raise A.error_de_disco(e, tr("preparar la versión nueva")) from e


# ------------------------------------------------------------------ cambiar la aplicación por la nueva
INSTALADOR = """#!/bin/bash
# Pone la versión nueva de Puerto Bravo en el lugar de la que hay cuando el juego se ha cerrado, y lo vuelve a abrir. Si algo
# falla, deja la que había. Lo escribe macos/actualizar.py, y lo que apunta lo lee juego/actualizador.py para contar qué ha pasado.
app={app}
nueva={nueva}
copia={copia}
registro={registro}
modo="$1"
mkdir -p "$(dirname "$registro")"
exec > "$registro" 2>&1

abrir() {{
    if [ "$modo" = avisar ]; then open -n -g "$app" --args "$1"; else open -n "$app" --args "$1"; fi
}}
fallo() {{
    echo "FALLO paso=$paso codigo=$1 motivo=$2"
    echo "TERMINADA mal $(date)"
    abrir --actualizacion-fallida
    exit 1
}}

echo "Instalador de Puerto Bravo. Actualizacion a la version {version}."
echo "EMPIEZA $(date)"
paso=esperar_cierre
echo "PASO $paso"
n=0
while kill -0 {pid} 2> /dev/null; do
    n=$((n + 1))
    [ "$n" -gt 180 ] && fallo 0 sigue_abierto
    sleep 0.5
done
paso=copiar_nueva
echo "PASO $paso"
rm -rf "$copia"
mv "$app" "$copia" || fallo $? copia
mv "$nueva" "$app"
codigo=$?
if [ "$codigo" -ne 0 ]; then
    rm -rf "$app"
    mv "$copia" "$app"
    fallo "$codigo" copia
fi
echo "RESULTADO $paso codigo=0"
echo "TERMINADA bien $(date)"
abrir --tras-actualizar
"""


@sustituye("juego.actualizador", "escribir_instalador", solo_app=True)
def escribir_instalador(nueva, programa=None, pid=None, version="", conservar_musica=False):
    """Escribe la orden que cambia la aplicación por la nueva con el juego ya cerrado. Devuelve su ruta."""
    from juego import actualizador as A
    trabajo = os.path.dirname(nueva)
    if conservar_musica:
        with open(os.path.join(trabajo, aplicacion.CONSERVAR_MUSICA), "w", encoding="utf-8"):
            pass
    ruta = os.path.join(trabajo, "instalar_actualizacion.sh")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(INSTALADOR.format(
            app=shlex.quote(aplicacion.paquete()), nueva=shlex.quote(os.path.join(nueva, aplicacion.NOMBRE + ".app")),
            copia=shlex.quote(os.path.join(trabajo, "anterior.app")), registro=shlex.quote(A.ruta_registro_instalador()),
            version=version, pid=int(os.getpid() if pid is None else pid)))
    return ruta


@sustituye("juego.actualizador", "lanzar_instalador", solo_app=True)
def lanzar_instalador(ruta_bat, al_frente=True):
    """En su propia sesión, para que siga cuando el juego se cierre."""
    subprocess.Popen(["/bin/bash", ruta_bat, "delante" if al_frente else "avisar"], cwd="/", stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)

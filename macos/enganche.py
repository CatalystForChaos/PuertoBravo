"""Cambia funciones del juego por las del Mac sin tocar ningún archivo suyo.

El juego original recibe cambios casi a diario y el port tiene que poder unirse con él sin conflictos. Por eso aquí no se
edita nada del original: cada módulo de macos/ dice qué sustituye, y el cambio se hace justo cuando Python acaba de cargar
el módulo original, antes de que nadie más lo use.

    @sustituye("juego.salidas", "disponibles")          # se ejecuta en lugar de la original
    def disponibles(): ...

    @envuelve("juego.voz", "Voz.paso")                  # recibe la original y decide cuándo la llama
    def paso(original, self): ...

    pon("juego.actualizador", "PAGINA_DESCARGAS", "https://...")          # un valor, no una función

    @al_cargar("juego.rutas", "DATA")                   # recibe el módulo entero, para lo que no se deja escribir de antemano
    def mover(rutas): ...

Con solo_app=True, el cambio se hace en la aplicación (macos/compilar.py) y no al jugar desde el código fuente.

Si el original deja de tener lo que se sustituye, activar() no falla en silencio: cargar ese módulo da SinSitio, con el
nombre de lo que falta. macos/revisar.py lo comprueba antes, sin abrir el juego, y avisa también cuando cambia por dentro.
"""
import functools
import inspect
import sys
from dataclasses import dataclass


class SinSitio(RuntimeError):
    """El original ya no tiene lo que el port sustituye."""


@dataclass
class Cambio:
    modulo: str
    nombre: str                                  # «disponibles» o, dentro de una clase, «Voz.paso»
    nuevo: object
    tipo: str = "sustituye"                      # sustituye, envuelve, pon o al_cargar
    solo_app: bool = False

    @property
    def donde(self):
        return f"{self.modulo}:{self.nombre}"


CAMBIOS = []


def _apuntador(tipo):
    def decorador(modulo, nombre, solo_app=False):
        def apuntar(funcion):
            CAMBIOS.append(Cambio(modulo, nombre, funcion, tipo, solo_app))
            return funcion
        return apuntar
    return decorador


sustituye = _apuntador("sustituye")
envuelve = _apuntador("envuelve")
al_cargar = _apuntador("al_cargar")                      # con el nombre de lo que mira o cambia, para que revisar.py lo vigile


def pon(modulo, nombre, valor, solo_app=False):
    CAMBIOS.append(Cambio(modulo, nombre, valor, "pon", solo_app))


def es_aplicacion():
    """¿Es la aplicación, y no el código fuente? Lo dice su programa, macos/lanzador.c, como en cualquier Python compilado."""
    return bool(getattr(sys, "frozen", False))


def _dueno(modulo, cambio):
    """Quién tiene ese nombre (el módulo o una clase suya) y el último trozo del nombre."""
    *camino, ultimo = cambio.nombre.split(".")
    dueno = modulo
    for parte in camino:
        dueno = getattr(dueno, parte, None)
    if dueno is None or inspect.getattr_static(dueno, ultimo, None) is None:
        raise SinSitio(f"El juego original ya no tiene {cambio.donde}, que el port del Mac sustituye. Revisa macos/ y ejecuta macos/revisar.py.")
    return dueno, ultimo


def _con_original(cambio, original):
    @functools.wraps(original)
    def puesta(*args, **kw):
        return cambio.nuevo(original, *args, **kw)
    return puesta


def aplicar(modulo):
    """Pone en un módulo recién cargado los cambios que le tocan."""
    for cambio in CAMBIOS:
        if cambio.modulo != modulo.__name__ or (cambio.solo_app and not es_aplicacion()):
            continue
        dueno, ultimo = _dueno(modulo, cambio)
        if cambio.tipo == "al_cargar":
            cambio.nuevo(modulo)
            continue
        crudo = inspect.getattr_static(dueno, ultimo)
        if cambio.tipo == "pon":
            setattr(dueno, ultimo, cambio.nuevo)
            continue
        suelto = isinstance(crudo, (staticmethod, classmethod))
        nuevo = _con_original(cambio, crudo.__func__ if suelto else crudo) if cambio.tipo == "envuelve" else cambio.nuevo
        setattr(dueno, ultimo, type(crudo)(nuevo) if suelto else nuevo)


class _Buscador:
    """Deja que Python encuentre cada módulo como siempre y, a los que tienen cambios, se los pone al acabar de cargarlos."""

    def find_spec(self, nombre, camino, destino=None):
        if not any(c.modulo == nombre for c in CAMBIOS):
            return None
        for otro in sys.meta_path:
            spec = None if otro is self else otro.find_spec(nombre, camino, destino)
            if spec is not None:
                break
        else:
            return None
        cargador = spec.loader
        # En la aplicación compilada, un mismo cargador trae todos los módulos: se prepara una sola vez.
        if cargador is not None and not getattr(cargador, "_puerto_bravo_mac", False):
            ejecutar = cargador.exec_module

            def exec_module(modulo):
                ejecutar(modulo)
                aplicar(modulo)
            cargador.exec_module = exec_module
            cargador._puerto_bravo_mac = True
        return spec


def activar():
    """A partir de aquí, cada módulo del original se carga con sus cambios; los que ya estaban cargados los reciben ahora."""
    if any(isinstance(b, _Buscador) for b in sys.meta_path):
        return
    sys.meta_path.insert(0, _Buscador())
    for nombre in {c.modulo for c in CAMBIOS}:
        if nombre in sys.modules:
            aplicar(sys.modules[nombre])

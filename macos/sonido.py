"""El sonido en el Mac: Core Audio en lugar de WASAPI y winmm, y la biblioteca de OpenAL Soft compilada para macOS.

Los dos motores del juego son los mismos que en Windows. Aquí solo se contesta a lo que preguntan: qué salidas hay, cuál es
la de por defecto y dónde está la biblioteca del sonido envolvente."""
import ctypes
import os

from .enganche import pon, sustituye

AQUI = os.path.dirname(os.path.abspath(__file__))
SISTEMA = 1                                         # kAudioObjectSystemObject
_core = None


def _clave(cuatro):
    return int.from_bytes(cuatro.encode("ascii"), "big")


class _Direccion(ctypes.Structure):                 # AudioObjectPropertyAddress
    _fields_ = [("selector", ctypes.c_uint32), ("ambito", ctypes.c_uint32), ("elemento", ctypes.c_uint32)]


def _bibliotecas():
    global _core
    if _core is None:
        audio = ctypes.CDLL("/System/Library/Frameworks/CoreAudio.framework/CoreAudio")
        base = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
        u32, vp = ctypes.c_uint32, ctypes.c_void_p
        audio.AudioObjectGetPropertyDataSize.argtypes = [u32, ctypes.POINTER(_Direccion), u32, vp, ctypes.POINTER(u32)]
        audio.AudioObjectGetPropertyData.argtypes = [u32, ctypes.POINTER(_Direccion), u32, vp, ctypes.POINTER(u32), vp]
        audio.AudioObjectSetPropertyData.argtypes = [u32, ctypes.POINTER(_Direccion), u32, vp, u32, vp]
        base.CFStringGetCString.argtypes = [vp, ctypes.c_char_p, ctypes.c_long, u32]
        base.CFStringGetCString.restype = ctypes.c_bool
        base.CFRelease.argtypes = [vp]
        # Core Audio se entera de lo que se enchufa con su propio hilo, y no solo cuando el juego atiende a la ventana.
        ninguno = vp(None)
        audio.AudioObjectSetPropertyData(SISTEMA, _Direccion(_clave("rnlp"), _clave("glob"), 0), 0, None, ctypes.sizeof(ninguno), ctypes.byref(ninguno))
        _core = audio, base
    return _core


def _tamano(objeto, propiedad, ambito="glob"):
    n = ctypes.c_uint32(0)
    if _bibliotecas()[0].AudioObjectGetPropertyDataSize(objeto, _Direccion(_clave(propiedad), _clave(ambito), 0), 0, None, n):
        return 0
    return n.value


def _leer(objeto, propiedad, destino, ambito="glob"):
    n = ctypes.c_uint32(ctypes.sizeof(destino))
    return not _bibliotecas()[0].AudioObjectGetPropertyData(objeto, _Direccion(_clave(propiedad), _clave(ambito), 0), 0, None, n, ctypes.byref(destino))


def _nombre(dispositivo):
    texto = ctypes.c_void_p()
    if not _leer(dispositivo, "lnam", texto) or not texto.value:
        return ""
    base = _bibliotecas()[1]
    letras = ctypes.create_string_buffer(1024)
    try:
        return letras.value.decode("utf-8", "replace").strip() if base.CFStringGetCString(texto, letras, len(letras), 0x08000100) else ""      # UTF-8
    finally:
        base.CFRelease(texto)


@sustituye("juego.salidas", "disponibles")
def disponibles():
    """Los nombres de las salidas de sonido conectadas ahora mismo. Lista vacía si no se puede saber."""
    try:
        lista = (ctypes.c_uint32 * (_tamano(SISTEMA, "dev#") // 4))()
        if not len(lista) or not _leer(SISTEMA, "dev#", lista):
            return []
        return [n for n in (_nombre(d) for d in lista if _tamano(d, "stm#", "outp")) if n]
    except (OSError, AttributeError):
        return []


@sustituye("juego.salidas", "por_defecto")
def por_defecto():
    """El nombre de la salida que macOS usa ahora. Cadena vacía si no se puede saber."""
    try:
        dispositivo = ctypes.c_uint32(0)
        return _nombre(dispositivo.value) if _leer(SISTEMA, "dOut", dispositivo) and dispositivo.value else ""
    except (OSError, AttributeError):
        return ""


@sustituye("juego.audio", "Mezclador._wasapi")
def _wasapi(sd, nombre=""):
    """El número que PortAudio da a esa salida o, sin nombre, a la de por defecto."""
    from juego import salidas
    try:
        for api in sd.query_hostapis():
            if api["name"] != "Core Audio":
                continue
            if not nombre:
                return api["default_output_device"] if api["default_output_device"] >= 0 else None
            for d in api["devices"]:
                info = sd.query_devices(d)
                if info["max_output_channels"] > 0 and salidas.coincide(nombre, info["name"]):
                    return d
    except (sd.PortAudioError, KeyError):
        pass
    return None


def _sin_ajustes(**ajustes):
    """El juego abre cada salida con unos ajustes que solo existen en WASAPI. Core Audio va sin ninguno."""
    return None


pon("sounddevice", "WasapiSettings", _sin_ajustes)


@sustituye("juego.audio_al", "ruta_dll")
def ruta_dll():
    """Dónde está OpenAL Soft: la compila macos/compilar_openal.sh. Vacío si no está, y entonces suena el motor clásico."""
    ruta = os.path.join(AQUI, "bibliotecas", "libopenal.dylib")
    return ruta if os.path.isfile(ruta) else ""


@sustituye("juego.audio_al", "disponible")
def disponible():
    return bool(ruta_dll())

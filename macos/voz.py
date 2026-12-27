"""La voz en el Mac: VoiceOver si está encendido y, si no, la voz del sistema.

El juego habla con dos cosas (juego/voz.py): un lector de pantalla y «la voz de Windows», que también usan sus canales aparte
(la radio de la policía, el GPS...). Aquí VoiceOver hace de lector, con los anuncios de accesibilidad de macOS, y la voz del
sistema hace de voz de Windows. Si se enciende o se apaga VoiceOver con el juego abierto, se pasa de una a otra.

La idea de los anuncios y del texto accesible en la ventana viene de la versión de Urh2006 para macOS
(https://github.com/Urh2006/PuertoBravo), con la misma licencia que el juego."""
import time

from .enganche import envuelve, sustituye

MIRAR_CADA = 1.0                 # segundos entre una mirada y otra a si VoiceOver está encendido
ARRANQUE = 1.0                   # lo que puede tardar la voz del sistema en empezar una frase
HABLA, CALLA = 2, 1              # como los estados de la voz de Windows: 2, hablando; 1, ha acabado
SIN_ANCHO = "\u200b"


def voiceover_activo():
    from AppKit import NSWorkspace
    return bool(NSWorkspace.sharedWorkspace().isVoiceOverEnabled())


def _en_principal(accion):
    """macOS solo admite estas llamadas desde el hilo de la ventana, y algunos mensajes del juego salen de otros hilos."""
    from Foundation import NSOperationQueue, NSThread
    if NSThread.isMainThread():
        accion()
    else:
        NSOperationQueue.mainQueue().addOperationWithBlock_(accion)


def anunciar(texto, interrumpir):
    """Le pide a VoiceOver que diga un texto. Sin ventana todavía no hay quien lo pida, y no hace nada."""
    import AppKit as ak
    app = ak.NSApp()
    if app is None:
        return
    ak.NSAccessibilityPostNotificationWithUserInfo(
        app.keyWindow() or app.mainWindow() or app, ak.NSAccessibilityAnnouncementRequestedNotification,
        {ak.NSAccessibilityAnnouncementKey: texto,
         ak.NSAccessibilityPriorityKey: ak.NSAccessibilityPriorityHigh if interrumpir else ak.NSAccessibilityPriorityMedium})


def mostrar(texto):
    """Deja un texto en la ventana para leerlo con VoiceOver o en la línea braille, sin decirlo."""
    import AppKit as ak
    app = ak.NSApp()
    ventana = app.keyWindow() if app is not None else None
    if ventana is None:
        return
    vista = ventana.contentView()
    vista.setAccessibilityElement_(True)
    vista.setAccessibilityRole_(ak.NSAccessibilityStaticTextRole)
    vista.setAccessibilityValue_(texto)


class VoiceOver:
    """Lo que juego/voz.py espera de un lector de pantalla."""
    name = "VoiceOver"

    def __init__(self):
        self.outputs = [self]
        self.fallidas = []
        self._dicho = None

    def is_active(self):
        return voiceover_activo()

    def speak(self, text, interrupt=False):
        self._dicho = text
        _en_principal(lambda: anunciar(text, interrupt))

    output = speak

    def braille(self, text):
        """VoiceOver ya lleva al braille lo que anuncia: aquí solo falta lo que no se ha dicho, como los subtítulos."""
        if text != self._dicho:
            _en_principal(lambda: mostrar(text))

    def silence(self):
        """macOS no tiene una orden para callar a VoiceOver: un anuncio sin nada que decir corta el que hubiera."""
        self._dicho = None
        _en_principal(lambda: anunciar(SIN_ANCHO, True))

    callar = silence


class _Estado:
    """La voz del sistema, preguntada como a la de Windows: salida.object.Status.RunningState."""

    def __init__(self, voz):
        self._voz = voz

    @property
    def Status(self):
        return self

    @property
    def RunningState(self):
        return HABLA if self._voz.hablando() else CALLA


class VozSistema:
    """La voz del sistema con las mismas órdenes que la de Windows (juego/sapi.py). macOS la lleva siempre a la salida de
    sonido de los ajustes del sistema."""
    name = "macOS"

    def __init__(self):
        from AVFoundation import AVSpeechSynthesizer
        self._motor = AVSpeechSynthesizer.alloc().init()
        self._velocidad = self._tono = 0
        self._volumen = 100
        self._voz = None
        self._pedida = -1e9
        self.object = _Estado(self)

    def is_active(self):
        return True

    def list_voices(self):
        """Los nombres de las voces instaladas: primero las del idioma del juego."""
        from AVFoundation import AVSpeechSynthesisVoice
        from juego import i18n
        todas = sorted(AVSpeechSynthesisVoice.speechVoices(), key=lambda v: (not str(v.language()).startswith(i18n.actual()), str(v.name())))
        return list(dict.fromkeys(f"{v.name()} ({v.language()})" for v in todas))

    def set_voice(self, nombre):
        from AVFoundation import AVSpeechSynthesisVoice
        self._voz = next(v for v in AVSpeechSynthesisVoice.speechVoices() if f"{v.name()} ({v.language()})" == nombre)

    def set_rate(self, valor):
        self._velocidad = valor

    def set_pitch(self, valor):
        self._tono = valor

    def set_volume(self, valor):
        self._volumen = valor

    def llevar_a(self, nombre):
        return bool(nombre)

    def hablando(self):
        """macOS tarda un poco en empezar cada frase: hasta entonces también cuenta como que habla."""
        if self._motor.isSpeaking():
            self._pedida = -1e9
            return True
        return time.monotonic() - self._pedida < ARRANQUE

    def speak(self, text, interrupt=False):
        _en_principal(lambda: self._decir(text, interrupt))

    output = speak

    def braille(self, text):
        _en_principal(lambda: mostrar(text))

    def silence(self):
        _en_principal(self._parar)

    callar = silence

    def _parar(self):
        self._pedida = -1e9
        self._motor.stopSpeakingAtBoundary_(0)                    # ahora mismo, sin acabar la palabra

    def _decir(self, texto, interrumpir):
        import AVFoundation as av
        from juego import i18n
        if interrumpir:
            self._parar()
        if not texto:
            return
        frase = av.AVSpeechUtterance.speechUtteranceWithString_(texto)
        voz = self._voz or av.AVSpeechSynthesisVoice.voiceWithLanguage_(i18n.actual())
        if voz is not None:
            frase.setVoice_(voz)
        normal = av.AVSpeechUtteranceDefaultSpeechRate
        tope = av.AVSpeechUtteranceMaximumSpeechRate if self._velocidad > 0 else av.AVSpeechUtteranceMinimumSpeechRate
        frase.setRate_(normal + abs(self._velocidad) / 10 * (tope - normal))      # de -10 a 10, como en Windows
        frase.setPitchMultiplier_(2 ** (self._tono / 10))                          # de la mitad al doble
        frase.setVolume_(self._volumen / 100)
        self._pedida = time.monotonic()
        self._motor.speakUtterance_(frase)


@envuelve("juego.lector", "crear_salida")
def crear_salida(original, avisar=None, clases=None):
    """VoiceOver, si está encendido. Si no, una lista de salidas vacía: el juego pasa entonces a la voz del sistema."""
    if clases is not None:
        return original(avisar, clases)
    lector = VoiceOver()
    if not voiceover_activo():
        lector.outputs = []
    return lector


@sustituye("juego.sapi", "clase")
def clase():
    return VozSistema


@envuelve("juego.voz", "Voz.paso")
def paso(original, self):
    """Con VoiceOver encendido o apagado a media partida, habla quien toca, salvo si se ha elegido siempre la voz del sistema. Un
    lector que no es de aquí, como los de mentira de las pruebas del original, se queda."""
    ahora = time.monotonic()
    nuestra = isinstance(self.salida, (VoiceOver, VozSistema, type(None)))
    if nuestra and not self.muda and ahora - getattr(self, "_mirado_voiceover", -1e9) > MIRAR_CADA:
        self._mirado_voiceover = ahora
        cfg = getattr(self, "cfg", None)
        activo = voiceover_activo()
        if self.sapi == activo and not (cfg is not None and cfg["voz_sapi"]):
            self.cambiar(not activo)
    original(self)

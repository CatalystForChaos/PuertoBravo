"""El teclado del Mac. macOS se queda con algunas combinaciones que el juego usa en Windows:

- Control con una flecha cambia de escritorio, y en el juego Control dispara mientras las flechas te mueven;
- Control F7 y Control F8, que en el juego callan la música y el ambiente, mueven el foco del teclado
  (https://support.apple.com/en-us/102650).

Así que Comando vale lo mismo que Control en todo el juego, y Opción con una tecla F vale como Control con esa tecla F.

Control y Opción a la vez son las teclas de VoiceOver: al usarlas, el Control que tenía el juego se suelta y no dispara."""
import functools

from .enganche import envuelve


@functools.cache
def _teclas():
    """(Comando y el Control que le toca, las teclas F, las que con Comando atiende macOS: salir, ocultar, minimizar, cerrar,
    cambiar de programa y Spotlight)."""
    import pygame as pg
    return ({pg.K_LGUI: pg.K_LCTRL, pg.K_RGUI: pg.K_RCTRL}, frozenset(getattr(pg, f"K_F{n}") for n in range(1, 13) if n != 4),
            frozenset((pg.K_q, pg.K_h, pg.K_m, pg.K_w, pg.K_TAB, pg.K_SPACE)))


def es_de_voiceover(ev):
    import pygame as pg
    return ev.type == pg.KEYDOWN and bool(ev.mod & pg.KMOD_CTRL) and bool(ev.mod & pg.KMOD_ALT)


def adaptar(ev):
    """La pulsación como la espera el juego. None si es para macOS."""
    import pygame as pg
    if ev.type not in (pg.KEYDOWN, pg.KEYUP):
        return ev
    comando, teclas_f, del_sistema = _teclas()
    if ev.key in comando:
        ev.key = comando[ev.key]
    if ev.mod & pg.KMOD_GUI:
        if ev.key in del_sistema and ev.type == pg.KEYDOWN:
            return None
        ev.mod = ev.mod & ~pg.KMOD_GUI | pg.KMOD_LCTRL
    if ev.key in teclas_f and ev.mod & pg.KMOD_ALT:
        ev.mod = ev.mod & ~pg.KMOD_ALT | pg.KMOD_LCTRL
    return ev


@envuelve("juego.app", "App.atender")
def atender(original, self, eventos):
    import pygame as pg
    eventos = list(eventos)
    if any(es_de_voiceover(ev) for ev in eventos):
        self.teclas -= {pg.K_LCTRL, pg.K_RCTRL}
        eventos = [ev for ev in eventos if not es_de_voiceover(ev)]
    return original(self, [ev for ev in map(adaptar, eventos) if ev is not None])

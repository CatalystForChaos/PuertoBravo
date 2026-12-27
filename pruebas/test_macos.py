"""El port del Mac (macos/): que encaje con el juego original, que cada pieza haga lo suyo y que se una con lo nuevo sin
romper nada. No abren ventana, no suenan y no hacen hablar a VoiceOver."""
import importlib
import io
import json
import os
import plistlib
import shutil
import subprocess
import sys
import tarfile
import time
import types

import pytest

if sys.platform != "darwin":
    pytest.skip("El port solo se usa en el Mac", allow_module_level=True)

import pygame

import macos
from macos import actualizar, aplicacion, dialogo, enganche, firma, ia_local, publicar, revisar, sincronizar, sistema, teclas, textos, voz

macos.instalar()

from juego import actualizacion_cambios, actualizador, audio, audio_al, componentes, ed25519, ia, informe_fallo, lector, procesador, registro, rutas, salidas, sapi, vozgen
from juego.voz import Voz


# ------------------------------------------------------------------ encajar con el original
def test_el_original_tiene_todo_lo_que_el_port_sustituye():
    graves, _ = revisar.comparar(revisar.original(revisar.RAIZ), revisar.cambios_del_port(), revisar.leer_revisado())
    assert graves == []


def test_revisar_encuentra_lo_que_falta_lo_que_cambia_y_lo_nuevo(tmp_path):
    (tmp_path / "juego").mkdir()
    archivo = tmp_path / "juego" / "x.py"
    archivo.write_text('import os\ndef a(n):\n    """Hace algo."""\n    return n\ndef b():\n    return os.startfile\n', encoding="utf-8")
    cambio = enganche.Cambio("juego.x", "a", lambda n: n)
    hay = revisar.original(str(tmp_path))
    revisado = revisar.aceptar(hay, {"juego/x.py:a": cambio}, {})
    assert set(revisado) == {"juego/x.py:a", "juego/x.py:b"}
    assert revisar.comparar(hay, {"juego/x.py:a": cambio}, revisado) == ([], [])

    archivo.write_text('import os\ndef a(n):\n    """Lo mismo, contado de otra manera."""\n    return n   # igual\ndef b():\n    return os.startfile\n', encoding="utf-8")
    assert revisar.comparar(revisar.original(str(tmp_path)), {"juego/x.py:a": cambio}, revisado) == ([], [])

    archivo.write_text("import os\ndef a(n):\n    return n + 1\ndef c():\n    return os.name\n", encoding="utf-8")
    graves, avisos = revisar.comparar(revisar.original(str(tmp_path)), {"juego/x.py:a": cambio}, revisado)
    assert graves == [] and [a.split(":")[1] for a in avisos] == ["a", "c"]

    archivo.write_text("def a(n, otro):\n    return n\n", encoding="utf-8")
    assert "Parameter" in revisar.comparar(revisar.original(str(tmp_path)), {"juego/x.py:a": cambio}, revisado)[0][0]
    archivo.write_text("def otra(n):\n    return n\n", encoding="utf-8")
    assert "nicht mehr" in revisar.comparar(revisar.original(str(tmp_path)), {"juego/x.py:a": cambio}, revisado)[0][0]


def test_las_pruebas_que_se_saltan_existen_y_dicen_por_que():
    from macos import plugin_pruebas
    for nombre, motivo in plugin_pruebas.DE_WINDOWS.items():
        archivo, funcion = nombre.split("::")
        with open(os.path.join(revisar.RAIZ, archivo), encoding="utf-8") as f:
            assert f"def {funcion}(" in f.read(), nombre
        assert len(motivo) > 10


@pytest.fixture
def modulo_de_mentira(tmp_path, monkeypatch):
    """Un módulo original inventado y una lista de cambios vacía."""
    (tmp_path / "original_x.py").write_text(
        "VALOR = 1\ndef doble(n):\n    return n * 2\nclass C:\n    @staticmethod\n    def s(n):\n        return n\n    def m(self, n):\n        return n\nusado = doble\n",
        encoding="utf-8")
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.setattr(enganche, "CAMBIOS", [])
    yield "original_x"
    sys.modules.pop("original_x", None)


def test_los_cambios_se_ponen_al_cargar_el_modulo(modulo_de_mentira):
    enganche.sustituye("original_x", "C.s")(lambda n: n + 100)
    enganche.envuelve("original_x", "doble")(lambda original, n: original(n) + 1)
    enganche.envuelve("original_x", "C.m")(lambda original, self, n: -original(self, n))
    enganche.pon("original_x", "VALOR", 7)
    import original_x
    for _ in range(2):
        assert (original_x.doble(5), original_x.C.s(1), original_x.C().s(1), original_x.C().m(3), original_x.VALOR) == (11, 101, 101, -3, 7)
        importlib.reload(original_x)                           # cargado otra vez, los lleva otra vez, y una sola


def test_lo_que_es_solo_de_la_aplicacion_no_cambia_el_codigo_fuente(modulo_de_mentira, monkeypatch):
    enganche.pon("original_x", "VALOR", 7, solo_app=True)
    enganche.al_cargar("original_x", "doble", solo_app=True)(lambda modulo: setattr(modulo, "nuevo", modulo.doble(4)))
    import original_x
    assert original_x.VALOR == 1 and not hasattr(original_x, "nuevo")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    importlib.reload(original_x)
    assert original_x.VALOR == 7 and original_x.nuevo == 8


def test_si_falta_lo_que_se_sustituye_se_dice_que_es(modulo_de_mentira):
    enganche.sustituye("original_x", "C.ya_no_esta")(lambda: None)
    with pytest.raises(enganche.SinSitio, match="C.ya_no_esta"):
        import original_x                                      # noqa: F401


# ------------------------------------------------------------------ teclado
def _tecla(k, mod=0, tipo=pygame.KEYDOWN):
    return pygame.event.Event(tipo, key=k, mod=mod, unicode="", scancode=0)


def test_comando_vale_como_control():
    ev = teclas.adaptar(_tecla(pygame.K_v, pygame.KMOD_LGUI))
    assert ev.key == pygame.K_v and ev.mod & pygame.KMOD_CTRL and not ev.mod & pygame.KMOD_GUI
    assert teclas.adaptar(_tecla(pygame.K_LGUI, pygame.KMOD_LGUI)).key == pygame.K_LCTRL
    assert teclas.adaptar(_tecla(pygame.K_RGUI, 0, pygame.KEYUP)).key == pygame.K_RCTRL


def test_lo_de_macos_con_comando_no_llega_al_juego():
    assert teclas.adaptar(_tecla(pygame.K_q, pygame.KMOD_LGUI)) is None
    assert teclas.adaptar(_tecla(pygame.K_q, pygame.KMOD_LGUI, pygame.KEYUP)) is not None      # soltarla sí, o se quedaría pulsada
    assert teclas.adaptar(_tecla(pygame.K_q, pygame.KMOD_LCTRL)).mod & pygame.KMOD_CTRL


def test_opcion_con_una_tecla_f_vale_como_control():
    assert teclas.adaptar(_tecla(pygame.K_F1, pygame.KMOD_LALT)).mod & pygame.KMOD_CTRL
    assert teclas.adaptar(_tecla(pygame.K_F4, pygame.KMOD_LALT)).mod & pygame.KMOD_ALT
    assert teclas.adaptar(_tecla(pygame.K_r, pygame.KMOD_LALT)).mod & pygame.KMOD_ALT


def test_el_juego_recibe_las_teclas_adaptadas(app):
    app.atender([_tecla(pygame.K_LGUI, pygame.KMOD_LGUI)])
    assert pygame.K_LCTRL in app.teclas
    app.atender([_tecla(pygame.K_LGUI, 0, pygame.KEYUP)])
    assert pygame.K_LCTRL not in app.teclas


def test_las_teclas_de_voiceover_no_disparan(app):
    app.atender([_tecla(pygame.K_LCTRL, pygame.KMOD_LCTRL)])
    assert pygame.K_LCTRL in app.teclas
    app.atender([_tecla(pygame.K_LALT, pygame.KMOD_LCTRL | pygame.KMOD_LALT), _tecla(pygame.K_RIGHT, pygame.KMOD_LCTRL | pygame.KMOD_LALT)])
    assert not app.teclas & {pygame.K_LCTRL, pygame.K_LALT, pygame.K_RIGHT}


# ------------------------------------------------------------------ voz
class MotorDeMentira:
    def __init__(self):
        self.frases, self.habla = [], False

    def speakUtterance_(self, frase):
        self.frases.append(frase)

    def isSpeaking(self):
        return self.habla

    def stopSpeakingAtBoundary_(self, donde):
        self.habla = False


@pytest.fixture
def voz_sistema():
    v = sapi.nueva()
    v._motor = MotorDeMentira()
    return v


def test_la_voz_del_sistema_hace_de_voz_de_windows(voz_sistema):
    assert isinstance(voz_sistema, voz.VozSistema)
    voz_sistema.speak("Hola")
    assert voz_sistema.object.Status.RunningState == 2           # pedida, aunque macOS aún no haya empezado
    voz_sistema._motor.habla = True
    assert voz_sistema.object.Status.RunningState == 2
    voz_sistema._motor.habla = False
    assert voz_sistema.object.Status.RunningState == 1
    voz_sistema.speak("Otra", interrupt=True)
    voz_sistema.silence()
    assert voz_sistema.object.Status.RunningState == 1


def test_velocidad_tono_y_volumen_van_de_un_extremo_al_otro(voz_sistema):
    import AVFoundation as av
    velocidades = []
    for v in (-10, 0, 10):
        voz_sistema.set_rate(v)
        voz_sistema.speak("Hola")
        velocidades.append(voz_sistema._motor.frases[-1].rate())
    assert velocidades == pytest.approx([av.AVSpeechUtteranceMinimumSpeechRate, av.AVSpeechUtteranceDefaultSpeechRate, av.AVSpeechUtteranceMaximumSpeechRate])
    voz_sistema.set_pitch(-10)
    voz_sistema.set_volume(50)
    voz_sistema.speak("Hola")
    assert (voz_sistema._motor.frases[-1].pitchMultiplier(), voz_sistema._motor.frases[-1].volume()) == pytest.approx((0.5, 0.5))


def test_se_puede_elegir_cualquiera_de_las_voces_de_la_lista(voz_sistema):
    nombre = sapi.voces()[-1]
    voz_sistema.set_voice(nombre)
    voz_sistema.speak("Hola")
    assert str(voz_sistema._motor.frases[-1].voice().name()) in nombre


def test_voiceover_apagado_deja_hablar_a_la_voz_del_sistema(monkeypatch):
    monkeypatch.setattr(voz, "voiceover_activo", lambda: False)
    assert lector.crear_salida().outputs == []
    v = Voz()
    assert v.sapi and isinstance(v.salida, voz.VozSistema)


def test_al_encender_o_apagar_voiceover_cambia_quien_habla(monkeypatch):
    encendido = [True]
    monkeypatch.setattr(voz, "voiceover_activo", lambda: encendido[0])
    monkeypatch.setattr(voz, "MIRAR_CADA", -1)
    v = Voz()
    v.cfg = {"voz_sapi": False}
    assert not v.sapi and isinstance(v.salida, voz.VoiceOver)
    encendido[0] = False
    v.paso()
    assert v.sapi and isinstance(v.salida, voz.VozSistema)
    encendido[0] = True
    v.paso()
    assert not v.sapi and isinstance(v.salida, voz.VoiceOver)
    v.cambiar(True)
    v.cfg = {"voz_sapi": True}
    v.paso()
    assert v.sapi                                                # quien ha elegido siempre la voz del sistema se queda con ella


@pytest.mark.parametrize("encendido", [True, False])
def test_un_lector_que_no_es_del_port_se_queda(encendido, monkeypatch):
    """Como los de mentira de las pruebas del original, que no pueden salir de otra manera en un Mac con VoiceOver apagado."""
    monkeypatch.setattr(voz, "voiceover_activo", lambda: encendido)
    v = Voz(muda=True)
    v.muda, v.salida = False, types.SimpleNamespace()
    ajeno = v.salida
    v.paso()
    assert v.salida is ajeno and not v.sapi


def test_los_subtitulos_van_al_braille_y_lo_anunciado_no_se_repite(monkeypatch):
    mostrado = []
    monkeypatch.setattr(voz, "mostrar", mostrado.append)
    monkeypatch.setattr(voz, "anunciar", lambda texto, interrumpir: None)
    s = voz.VoiceOver()
    s.speak("Dicho")
    s.braille("Dicho")
    s.braille("Solo subtítulo")
    assert mostrado == ["Solo subtítulo"]


# ------------------------------------------------------------------ sonido
def test_la_salida_por_defecto_es_una_de_las_conectadas():
    lista = salidas.disponibles()
    if not lista:
        pytest.skip("Este equipo no tiene ninguna salida de sonido")
    assert salidas.por_defecto() in lista and salidas.presente(salidas.por_defecto())


def test_core_audio_se_abre_sin_los_ajustes_de_wasapi():
    import sounddevice as sd
    apis = [{"name": "Core Audio", "default_output_device": 4, "devices": [3, 4]}]
    nombres = {3: ("Micrófono", 0), 4: ("Altavoces", 2)}
    falso = types.SimpleNamespace(query_hostapis=lambda: apis, PortAudioError=sd.PortAudioError,
                                  query_devices=lambda d: {"name": nombres[d][0], "max_output_channels": nombres[d][1]})
    abrir = audio.Mezclador._wasapi
    assert (abrir(falso), abrir(falso, "Altavoces"), abrir(falso, "Micrófono"), abrir(falso, "Otra")) == (4, 4, None, None)
    assert sd.WasapiSettings(auto_convert=True) is None


def test_openal_carga_con_sus_efectos():
    if not audio_al.disponible():
        pytest.skip("Falta la biblioteca: macos/compilar_openal.sh")
    assert audio_al._cargar(audio_al.ruta_dll()).con_efx


def test_un_mac_no_cuenta_como_procesador_antiguo():
    assert procesador.moderno() and not procesador.moderno({"SSE3": False})


# ------------------------------------------------------------------ sistema
@pytest.mark.parametrize("preferido, lang", [("de-DE", "de_DE.UTF-8"), ("zh-Hans-CN", "zh_CN.UTF-8"), ("es-419", "es.UTF-8"), ("pt", "pt.UTF-8")])
def test_el_idioma_sale_de_los_ajustes_del_mac(preferido, lang, monkeypatch):
    import locale
    from juego import i18n
    monkeypatch.setenv("LANG", "fr_FR.UTF-8")
    monkeypatch.setenv("LC_ALL", "fr_FR.UTF-8")
    antes = locale.setlocale(locale.LC_CTYPE)
    try:
        sistema.poner_idioma([preferido, "en-US"])
        assert os.environ["LANG"] == lang and "LC_ALL" not in os.environ
        assert i18n.idioma_del_sistema() == preferido[:2]
    finally:
        locale.setlocale(locale.LC_CTYPE, antes)


def test_la_memoria_tiene_sentido():
    total, libre = procesador.memoria()
    assert 1 < total and 0 < libre < total


def test_el_registro_no_dice_quien_juega(monkeypatch):
    monkeypatch.setenv("USER", "nombreinventado")
    monkeypatch.setattr(registro, "_ocultos", set())
    monkeypatch.setattr(registro, "_rutas_ocultas", [])
    registro._preparar_filtro()
    assert "nombreinventado" in registro._ocultos
    assert "<tmpdir>" in [marca for _, marca in registro._rutas_ocultas]


def test_solo_se_abre_un_juego(monkeypatch, tmp_path):
    import main
    from juego import enlinea, rutas
    avisos = []
    monkeypatch.setattr(enlinea, "varias_instancias", lambda: False)
    monkeypatch.setattr(rutas, "carpeta_data", lambda *partes: str(tmp_path))
    monkeypatch.setattr(dialogo, "avisar", lambda *a: avisos.append(a))
    assert main.ya_abierto() is False
    assert main.ya_abierto() is True and len(avisos) == 1
    sistema._unico.close()
    assert main.ya_abierto() is False
    sistema._unico.close()


def test_la_ventana_se_pone_delante_una_sola_vez(app, monkeypatch):
    from juego import app as modulo
    veces = []
    monkeypatch.delenv("SDL_MAC_BACKGROUND_APP", raising=False)
    monkeypatch.setattr(modulo, "al_frente", lambda modo="delante": veces.append(modo))
    app._dibujar("Cargando")
    assert veces == []                                           # en las pruebas no hay ventana
    app.fuente = app.fuente_g = pygame.font.Font(None, 20)
    app.pantalla = pygame.Surface((900, 420))
    monkeypatch.setattr(pygame.display, "flip", lambda: None)
    app._dibujar("Cargando")
    app._dibujar("Cargando")
    assert veces == ["delante"]
    app._ya_delante = False
    monkeypatch.setattr(sys, "argv", ["Puerto Bravo", "--tras-actualizar"])
    app._dibujar("Cargando")
    app.pantalla = None
    assert veces == ["delante"]                                  # tras actualizar lo decide el juego, según las opciones


def test_abrir_y_mostrar_usan_las_ordenes_de_macos(monkeypatch):
    hechas = []
    monkeypatch.setattr(sistema, "_ordenar", lambda *o: hechas.append(o) or "")
    sistema.abrir("https://example.com")
    assert informe_fallo.mostrar_en_carpeta("/tmp/x.zip")
    assert hechas == [("/usr/bin/open", "https://example.com"), ("/usr/bin/open", "-R", "/tmp/x.zip")]
    with pytest.raises(OSError):
        monkeypatch.undo()
        sistema._ordenar("/usr/bin/false")


def test_la_prueba_del_motor_de_voz_se_abre_con_el_port():
    orden = vozgen.orden_prueba()
    assert orden[:4] == [sys.executable, "-m", "macos", vozgen.ARG_PRUEBA] and orden[4] == vozgen.carpeta_motor()


# ------------------------------------------------------------------ el modelo de IA del propio ordenador
def test_el_programa_del_modelo_se_descomprime_y_se_encuentra(monkeypatch, tmp_path):
    origen = tmp_path / "llama-server"
    origen.write_text("programa")

    def bajar(url, destino, tamano, sha256, *resto):
        assert url.startswith("https://github.com/ggml-org/llama.cpp/releases/") and "macos" in url and len(sha256) == 64
        with tarfile.open(destino, "w:gz") as t:
            t.add(origen, "build/bin/llama-server")
    monkeypatch.setattr(ia, "carpeta_local", lambda: str(tmp_path / "ia"))
    monkeypatch.setattr(ia, "_bajar", bajar)
    seguido = []
    ia_local.instalar_local(lambda *a: seguido.append(a), "ligero")
    assert ia._archivos_locales()[0].endswith("programa/build/bin/llama-server") and seguido[0][0] == "ligero"
    assert not [n for n in os.listdir(tmp_path / "ia") if n.endswith(".gz")]


def test_si_el_modelo_se_cierra_antes_el_vigia_no_toca_nada():
    modelo = subprocess.Popen(["/bin/sleep", "0.3"])
    vigia = subprocess.Popen([sys.executable, "-I", "-c", ia_local.VIGIA, str(os.getpid()), str(modelo.pid)], stderr=subprocess.PIPE)
    modelo.wait(10)
    assert vigia.wait(10) == 0 and vigia.stderr.read() == b""


def test_si_el_juego_se_cierra_mal_el_modelo_no_se_queda_abierto():
    codigo = ("import os, subprocess, sys\nfrom macos import ia_local\n"
              "p = subprocess.Popen(['/bin/sleep', '60'])\nassert ia_local._atar_al_juego(p)\nprint(p.pid, flush=True)\nos._exit(1)\n")
    pid = int(subprocess.run([sys.executable, "-c", codigo], cwd=revisar.RAIZ, stdout=subprocess.PIPE, timeout=30).stdout)
    fin = time.monotonic() + 15
    while time.monotonic() < fin:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return
        time.sleep(0.1)
    os.kill(pid, 9)
    pytest.fail("El modelo seguía abierto")


# ------------------------------------------------------------------ la aplicación y los datos de quien juega
def _escribir(raiz, archivos):
    for nombre, texto in archivos.items():
        ruta = os.path.join(str(raiz), *nombre.split("/"))
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(texto)


def _leer(*partes):
    with open(os.path.join(*(str(p) for p in partes)), encoding="utf-8") as f:
        return f.read()


def test_en_la_aplicacion_todas_las_rutas_del_juego_van_a_la_biblioteca(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", "/Applications/Puerto Bravo.app/Contents/MacOS/Puerto Bravo")
    spec = importlib.util.spec_from_file_location("rutas_de_prueba", rutas.__file__)
    r = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(r)
    assert r.DATA.startswith("/Applications/")
    aplicacion.mover_data(r)
    todas = [v for v in vars(r).values() if isinstance(v, str) and "/data" in v and not v.startswith("Rutas")]
    assert r.base() == str(tmp_path / "Library/Application Support/Puerto Bravo") and len(todas) > 8
    assert all(v.startswith(r.base() + "/data") for v in todas), todas


@pytest.fixture
def datos(tmp_path):
    """Los datos de una versión y la carpeta de quien juega, que ya tiene los de la anterior y cosas suyas."""
    de_serie, data = tmp_path / "de_serie", tmp_path / "suya" / "data"
    comunes = {"datos/a.pbd": "1", "docs/manual.html": "1", "musica/calle/uno.ogg": "1", "voces/x.txt": "1", "datos/voces_puente/faro_es/1.ogg": "1",
               "mods/uno.pbm": "uno", "mods/dos.pbm": "dos", "mods/tres.pbm": "tres", "componentes_de_serie.json": '{"de_serie": {"docs-es": 3, "voces-es": 2}}'}
    _escribir(de_serie, comunes)
    os.makedirs(data)
    aplicacion.poner_datos(str(de_serie), str(data))
    aplicacion.poner_mods(str(de_serie), str(data))
    _escribir(data, {"partidas/partida_1.pbs": "mía"})
    _escribir(de_serie, {"datos/b.pbd": "2", "docs/manual.html": "2", "musica/calle/uno.ogg": "2", "musica/calle/dos.ogg": "2", "mods/uno.pbm": "uno 2",
                         "mods/dos.pbm": "dos 2", "mods/tres.pbm": "tres 2"})
    os.remove(de_serie / "datos" / "a.pbd")
    return de_serie, data


def _al_dia(datos):
    aplicacion.poner_datos(*map(str, datos))
    aplicacion.poner_mods(*map(str, datos))


def test_una_version_nueva_trae_lo_suyo_y_no_toca_lo_de_quien_juega(datos):
    _, data = datos
    _escribir(data, {"mods/uno.pbm": "cambiado por mí"})
    os.rename(data / "mods" / "dos.pbm", data / "mods" / "dos.pbm.desactivado")
    _al_dia(datos)
    assert _leer(data, "docs/manual.html") == "2" and _leer(data, "musica/calle/uno.ogg") == "2"
    assert os.path.exists(data / "datos" / "b.pbd") and not os.path.exists(data / "datos" / "a.pbd")          # datos, como un espejo
    assert _leer(data, "partidas/partida_1.pbs") == "mía"
    assert _leer(data, "mods/uno.pbm") == "cambiado por mí" and _leer(data, "mods/tres.pbm") == "tres 2"
    assert _leer(data, "mods/dos.pbm.desactivado") == "dos" and not os.path.exists(data / "mods" / "dos.pbm")


def test_los_componentes_mas_nuevos_que_la_version_se_quedan(datos):
    de_serie, data = datos
    _escribir(data, {"docs/manual.html": "componente", "voces/faro_es/1.ogg": "componente", "componentes.json": json.dumps(
        {"instalados": {"docs-es": 4, "voces-es": 9}, "archivos": {"docs-es": ["data/docs/manual.html"], "voces-es": ["data/voces/faro_es/1.ogg"]}})})
    _al_dia(datos)
    assert _leer(data, "docs/manual.html") == "componente" and not os.path.exists(data / "datos" / "voces_puente" / "faro_es" / "1.ogg")
    _escribir(de_serie, {"componentes_de_serie.json": '{"de_serie": {"docs-es": 4, "voces-es": 9}}'})
    _al_dia(datos)
    assert _leer(data, "docs/manual.html") == "2" and os.path.exists(data / "datos" / "voces_puente" / "faro_es" / "1.ogg")


def test_con_mi_musica_solo_se_anade_la_que_falta(datos):
    _, data = datos
    _escribir(data, {"musica/calle/uno.ogg": "la mía", "actualizacion/" + aplicacion.CONSERVAR_MUSICA: ""})
    _al_dia(datos)
    assert _leer(data, "musica/calle/uno.ogg") == "la mía" and _leer(data, "musica/calle/dos.ogg") == "2"


def test_los_datos_solo_se_ponen_si_la_version_del_juego_es_otra(tmp_path):
    assert not aplicacion.al_dia(str(tmp_path))
    _escribir(tmp_path, {aplicacion.NOTA: macos.ficha()["version"] + "\n"})
    assert aplicacion.al_dia(str(tmp_path))
    _escribir(tmp_path, {aplicacion.NOTA: "0.1\n"})
    assert not aplicacion.al_dia(str(tmp_path))


def test_la_version_lleva_detras_nuestra_revision(monkeypatch):
    for ficha, esperada in (({"version": "1.8.10"}, "1.8.10"), ({"version": "1.8.10", "revision": 2}, "1.8.10.2"), ({"version": "1.9", "revision": 1}, "1.9.0.1")):
        monkeypatch.setattr(macos, "ficha", lambda: ficha)
        assert macos.version() == esperada
        assert actualizador.clave_version(esperada) >= actualizador.clave_version(ficha["version"])


# ------------------------------------------------------------------ actualizar
SEMILLA = bytes(range(32))
PUBLICA = firma.publica(SEMILLA).hex()
APP = aplicacion.NOMBRE + ".app"
IGUAL = os.urandom(3000).hex()                                    # lo que no cambia de una versión a otra, y no se deja comprimir


def _red(carpeta=None, pedidas=None):
    """Internet de mentira: cada dirección da el archivo de ese nombre de la carpeta, entero o a trozos."""
    def abrir(url, tiempo=0, desde=0, hasta=None):
        actualizador.comprobar_url(url)
        if pedidas is not None:
            pedidas.append(url)
        ruta = os.path.join(str(carpeta), url.rsplit("/", 1)[1])
        if carpeta is None or not os.path.exists(ruta):
            raise OSError("no hay " + url)
        with open(ruta, "rb") as f:
            f.seek(desde)
            r = io.BytesIO(f.read() if hasta is None else f.read(hasta - desde + 1))
        r.status = 206 if desde or hasta is not None else 200
        return r
    return abrir


def test_el_repositorio_y_la_clave_estan_puestos():
    assert "PENDIENTE" not in macos.REPOSITORIO and macos.REPOSITORIO.count("/") == 1 and not macos.REPOSITORIO.startswith("hxebolax/")
    assert len(bytes.fromhex(macos.CLAVE_PUBLICA)) == 32 and macos.CLAVE_PUBLICA not in actualizador.CLAVES_PUBLICAS


@pytest.mark.parametrize("fuente", actualizador.FUENTES)
def test_las_versiones_salen_de_aqui_y_los_componentes_de_donde_siempre(fuente):
    pedidas = []
    with pytest.raises(actualizador.ErrorRed):
        actualizador.comprobar(fuente, "https://otra.example/version.json", abrir=_red(pedidas=pedidas))
    assert pedidas == [f"https://github.com/{macos.REPOSITORIO}/releases/latest/download/version.json"]
    pedidas.clear()
    with pytest.raises(actualizador.ErrorRed):
        componentes.consultar(fuente, "https://otra.example/version.json", abrir=_red(pedidas=pedidas))
    servidor = "https://xebolax.synology.me/PuertoBravo/componentes/componentes.json"
    github = "https://github.com/hxebolax/PuertoBravo/releases/download/componentes/componentes.json"
    assert pedidas == {"servidor": [servidor], "github": [github], "ambas": [servidor, github], "personalizada": ["https://otra.example/componentes/componentes.json"]}[fuente]


@pytest.fixture
def publicada(tmp_path, monkeypatch):
    """Una aplicación pequeña instalada, la 1.0, y publicada la 1.1, firmada con una clave de prueba. Devuelve (instalada, carpeta publicada)."""
    comun = {"Contents/MacOS/" + aplicacion.NOMBRE: "programa 1", "Contents/Resources/igual.txt": IGUAL, "Contents/Resources/cambia.txt": "1",
             "Contents/Resources/sobra.txt": "1", "Contents/Resources/corto.txt": "corto"}
    vieja, nueva, salida = tmp_path / "Aplicaciones" / APP, tmp_path / "hecha" / APP, tmp_path / "publicada"
    for app in (vieja, nueva):
        _escribir(app, comun)
        os.chmod(app / "Contents" / "MacOS" / aplicacion.NOMBRE, 0o755)
        with open(app / "Contents" / "Info.plist", "wb") as f:
            plistlib.dump({"LSMinimumSystemVersion": "11.0"}, f)
    publicar.comprimir(str(vieja), str(tmp_path / "vieja.zip"))
    _escribir(nueva, {"Contents/MacOS/" + aplicacion.NOMBRE: "programa 2", "Contents/Resources/cambia.txt": "2", "Contents/Resources/nuevo.txt": "2"})
    os.remove(nueva / "Contents" / "Resources" / "sobra.txt")
    monkeypatch.setattr(publicar, "version", lambda: "1.1")
    publicar.preparar(str(nueva), str(salida), [("1.0", publicar.contenido(tmp_path / "vieja.zip"))])
    publicar.firmar(str(salida), SEMILLA, PUBLICA)
    monkeypatch.setattr(actualizar, "CLAVE_PUBLICA", PUBLICA)
    monkeypatch.setattr(aplicacion, "paquete", lambda: str(vieja))
    monkeypatch.setattr(aplicacion, "carpeta", lambda: str(tmp_path / "suya"))
    for c in enganche.CAMBIOS:                                    # lo que en la aplicación de verdad se pone al cargar el juego
        modulo = sys.modules.get(c.modulo)
        if c.solo_app and modulo in (actualizador, actualizacion_cambios):
            original = getattr(modulo, c.nombre)
            monkeypatch.setattr(modulo, c.nombre, enganche._con_original(c, original) if c.tipo == "envuelve" else c.nuevo)
    return vieja, salida


def _instalar(tmp_path, nueva, **mas):
    """Ejecuta la orden que cambia la aplicación, con un «open» que solo apunta con qué se habría abierto."""
    _escribir(tmp_path, {"bin/open": '#!/bin/bash\necho "$@" > "$(dirname "$0")/abierta"\n'})
    os.chmod(tmp_path / "bin" / "open", 0o755)
    antes = subprocess.Popen(["/bin/sleep", "0.2"])                # el juego que se está cerrando
    orden = actualizador.escribir_instalador(nueva, version="1.1", pid=antes.pid, **mas)
    hecho = subprocess.Popen(["/bin/bash", orden, "avisar"], env=dict(os.environ, PATH=f"{tmp_path / 'bin'}:/usr/bin:/bin"))
    antes.wait(10)
    hecho.wait(30)
    return _leer(tmp_path, "bin/abierta")


@pytest.mark.parametrize("solo_cambios", [True, False])
def test_actualizar_de_principio_a_fin(publicada, tmp_path, solo_cambios):
    vieja, salida = publicada
    info = actualizador.comprobar(abrir=_red(salida), version_actual="1.0")
    trabajo = str(tmp_path / "suya" / "data" / "actualizacion")
    assert info.version == "1.1" and info.parche.tamano < info.tamano
    if solo_cambios:
        nueva = actualizacion_cambios.preparar(info, trabajo, abrir=_red(salida))
    else:
        nueva = actualizador.extraer(actualizador.descargar(info, trabajo, abrir=_red(salida)), os.path.join(trabajo, "nueva"))
    abierta = _instalar(tmp_path, nueva)
    recursos = vieja / "Contents" / "Resources"
    assert _leer(vieja, "Contents/MacOS", aplicacion.NOMBRE) == "programa 2" and os.access(vieja / "Contents" / "MacOS" / aplicacion.NOMBRE, os.X_OK)
    assert _leer(recursos, "cambia.txt") == _leer(recursos, "nuevo.txt") == "2" and _leer(recursos, "igual.txt") == IGUAL and not os.path.exists(recursos / "sobra.txt")
    assert "-g" in abierta and abierta.strip().endswith(f"{APP} --args --tras-actualizar")
    assert actualizador.leer_registro_instalador()["bien"] is True


def test_un_archivo_estropeado_de_la_que_hay_se_trae_de_la_completa(publicada, tmp_path):
    vieja, salida = publicada
    _escribir(vieja, {"Contents/Resources/corto.txt": "estropeado"})
    info = actualizador.comprobar(abrir=_red(salida), version_actual="1.0")
    nueva = actualizacion_cambios.preparar(info, str(tmp_path / "trabajo"), abrir=_red(salida))
    assert _leer(nueva, APP, "Contents/Resources/corto.txt") == "corto"


def test_si_no_se_puede_cambiar_vuelve_la_de_antes_y_se_dice(publicada, tmp_path):
    vieja, _ = publicada
    nueva = tmp_path / "suya" / "data" / "actualizacion" / "nueva"
    os.makedirs(nueva)                                            # sin la aplicación nueva dentro
    abierta = _instalar(tmp_path, str(nueva))
    assert _leer(vieja, "Contents/MacOS", aplicacion.NOMBRE) == "programa 1" and "--actualizacion-fallida" in abierta
    r = actualizador.leer_registro_instalador()
    assert r["bien"] is False and r["paso"] == "copiar_nueva" and "copiar la versión nueva" in actualizador.motivo_del_fallo()


def test_solo_vale_lo_firmado_con_nuestra_clave(publicada, monkeypatch):
    _, salida = publicada
    monkeypatch.setattr(actualizar, "CLAVE_PUBLICA", actualizador.CLAVES_PUBLICAS[0])
    with pytest.raises(actualizador.ErrorFirma):
        actualizador.comprobar(abrir=_red(salida), version_actual="1.0")


def test_no_se_firma_lo_que_no_coincide(publicada, tmp_path):
    _, salida = publicada
    with pytest.raises(SystemExit, match="CLAVE_PUBLICA"):
        publicar.firmar(str(salida), bytes(32), PUBLICA)
    with open(salida / "PuertoBravo-Mac_v1.1.zip", "ab") as f:
        f.write(b"x")
    with pytest.raises(SystemExit, match="PuertoBravo-Mac"):
        publicar.firmar(str(salida), SEMILLA, PUBLICA)
    assert ed25519.verificar(bytes.fromhex(PUBLICA), b"hola", firma.firmar(SEMILLA, b"hola"))


def test_una_version_para_un_macos_mas_nuevo_no_se_ofrece(publicada):
    _, salida = publicada
    m = json.loads(_leer(salida, "version.json"))
    publicar.escribir(str(salida), dict(m, macos="99.1"))
    publicar.firmar(str(salida), SEMILLA, PUBLICA)
    with pytest.raises(actualizador.ErrorActualizacion, match="necesita macOS 99.1"):
        actualizador.comprobar(abrir=_red(salida), version_actual="1.0")


def test_lo_nuevo_del_mac_va_delante_y_en_el_idioma_de_quien_juega(monkeypatch):
    from juego import i18n
    m = {"novedades": "Las del juego.", "novedades_mac": {"es": "Arreglo.", "en": "Fix.", "de": "Korrektur."}}
    assert actualizador.notas_en_mi_idioma(m) == "Cambios en la edición para Mac: Arreglo.\nLas del juego."
    monkeypatch.setattr(i18n, "actual", lambda: "de")
    assert "Korrektur." in actualizador.notas_en_mi_idioma(m)
    monkeypatch.setattr(i18n, "actual", lambda: "pl")
    assert "Fix." in actualizador.notas_en_mi_idioma(m) and actualizador.notas_en_mi_idioma({"novedades": "Solo."}) == "Solo."


def test_sin_permiso_o_desde_un_sitio_provisional_se_dice_que_hacer(tmp_path, monkeypatch):
    app = tmp_path / "x" / APP
    os.makedirs(app)
    monkeypatch.setattr(aplicacion, "paquete", lambda: str(app))
    assert aplicacion.problema_de_sitio() == "" and actualizar.problemas_para_instalar("") == []
    os.chmod(tmp_path / "x", 0o555)
    try:
        assert "permiso" in aplicacion.problema_de_sitio()
    finally:
        os.chmod(tmp_path / "x", 0o755)
    monkeypatch.setattr(aplicacion, "paquete", lambda: "/private/var/folders/a/T/AppTranslocation/B/d/" + APP)
    assert "provisional" in aplicacion.problema_de_sitio() and actualizar.problema_para_descargar(lambda: "otra cosa") == aplicacion.problema_de_sitio()


def test_el_menu_dice_de_donde_sale_cada_cosa(robot, monkeypatch):
    from juego import menus_actualizar as M
    app = robot.app
    monkeypatch.setattr(M, "VERSION", "1.8.10.3")
    M.opciones(app)
    menu = app.pila[-1]
    fuente = next(o for o in menu.opciones if o.texto.startswith("Actualizar desde"))
    assert fuente.texto == "Actualizar desde, para los componentes: las dos, el servidor del juego y GitHub" and "página de GitHub de esta edición" in fuente.ayuda
    assert menu.opciones[0].texto.endswith("1.8.10.3")
    M.buscar(app)
    assert app.pila[-1].titulo == "Buscando actualizaciones en GitHub" and app.cfg["act_fuente"] == "ambas"
    robot.frames(3)
    M.a_mano(app)
    assert not any(p in o.texto + (o.ayuda or "") for o in app.pila[-1].opciones for p in ("Windows", "explorador"))


def test_los_textos_del_port_estan_en_los_tres_idiomas_y_con_sus_huecos():
    import re
    for texto, otros in textos.TEXTOS.items():
        assert set(otros) == {"en", "de"}, texto
        for t in otros.values():
            assert t and sorted(re.findall(r"{\w+}", t)) == sorted(re.findall(r"{\w+}", texto)), texto
    assert textos.en("Dos. Cierra el juego", "pl") == "Two. Quit the game" and textos.en("Dos. Cierra el juego", "es") == "Dos. Cierra el juego"


def test_todo_lo_que_dice_el_port_esta_traducido():
    """Cada tr() de macos/ está en el catálogo inglés del juego o en macos/textos.py."""
    import ast
    from juego import i18n
    faltan = []
    for n in sorted(os.listdir(os.path.join(revisar.RAIZ, "macos"))):
        if n.endswith(".py"):
            for nodo in ast.walk(ast.parse(_leer(revisar.RAIZ, "macos", n))):
                if isinstance(nodo, ast.Call) and getattr(nodo.func, "id", getattr(nodo.func, "attr", "")) in ("tr", "del_sistema") and nodo.args:
                    texto = nodo.args[0].value if isinstance(nodo.args[0], ast.Constant) else None
                    if texto and texto not in textos.TEXTOS and texto not in i18n.catalogo("en"):
                        faltan.append(texto)
    assert faltan == []


# ------------------------------------------------------------------ unirse con lo nuevo del original
@pytest.fixture
def copia(tmp_path, monkeypatch):
    """Un original y nuestra copia, en pequeño. Devuelve (publicar una versión en el original, carpeta de la copia, su dirección, git en la copia)."""
    for nombre, valor in (("GIT_AUTHOR_NAME", "x"), ("GIT_AUTHOR_EMAIL", "x@example.com"), ("GIT_COMMITTER_NAME", "x"), ("GIT_COMMITTER_EMAIL", "x@example.com"),
                          ("GIT_CONFIG_GLOBAL", os.devnull)):
        monkeypatch.setenv(nombre, valor)
    original, nuestra = tmp_path / "original", tmp_path / "nuestra"

    def git(donde, *orden):
        return subprocess.run(("git", "-C", str(donde)) + orden, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8").stdout.strip()

    def publicar(archivos, etiqueta=""):
        for nombre, texto in archivos.items():
            (original / nombre).parent.mkdir(parents=True, exist_ok=True)
            (original / nombre).write_text(texto, encoding="utf-8")
        git(original, "add", "-A")
        git(original, "commit", "-qm", "algo")
        if etiqueta:
            git(original, "tag", etiqueta)
        return git(original, "rev-parse", "HEAD")
    original.mkdir()
    git(original, "init", "-q", "-b", "main")
    primero = publicar({"juego/__init__.py": 'VERSION = "1.0"\n', "juego/x.py": "a = 1\n", "CLAUDE.md": "original\n"}, "v1.0")
    git(tmp_path, "clone", "-q", str(original), str(nuestra))
    (nuestra / "macos").mkdir()
    (nuestra / "macos" / "original.json").write_text(json.dumps({"commit": primero}))
    (nuestra / "CLAUDE.md").write_text("nuestro\n")
    git(nuestra, "add", "-A")
    git(nuestra, "commit", "-qm", "port")
    monkeypatch.setattr(sincronizar, "RAIZ", str(nuestra))
    monkeypatch.setattr(sincronizar, "FICHA", str(nuestra / "macos" / "original.json"))
    monkeypatch.setattr(sincronizar, "revisar", lambda: ([], []))
    return publicar, nuestra, str(original), lambda *o: git(nuestra, *o)


def test_sin_nada_nuevo_no_hace_nada(copia, capsys):
    _, _, original, git = copia
    antes = git("rev-parse", "HEAD")
    assert sincronizar.main(["--mirar", "--original", original]) == 0
    assert capsys.readouterr().out == "commit=\n"
    assert sincronizar.main(["--original", original]) == 0 and git("rev-parse", "HEAD") == antes


def test_lo_que_aun_no_es_una_version_no_se_une(copia, capsys):
    publicar, nuestra, original, git = copia
    nueve = publicar({"juego/y.py": "b = 1\n"}, "v1.9")
    diez = publicar({"juego/y.py": "b = 2\n"}, "v1.10")
    git("-C", original, "tag", "-am", "con su texto", "v1.11", diez)
    ultimo = publicar({"juego/y.py": "a medias\n"}, "componentes")
    assert sincronizar.ultima_version(original) == diez != nueve
    assert sincronizar.main(["--mirar", "--original", original, "--rama", "main"]) == 0
    assert capsys.readouterr().out == f"commit={ultimo}\n"


def test_lo_nuevo_se_une_solo_y_queda_apuntado(copia, capsys, tmp_path):
    publicar, nuestra, original, git = copia
    nuevo = publicar({"juego/__init__.py": 'VERSION = "1.1"\n', "juego/y.py": "b = 1\n", "CLAUDE.md": "original, otra vez\n"}, "v1.1")
    assert sincronizar.main(["--mirar", "--original", original]) == 0
    assert capsys.readouterr().out == f"commit={nuevo}\n"
    hoja = tmp_path / "hoja.md"
    assert sincronizar.main(["--original", original, "--informe", str(hoja)]) == 0
    assert (nuestra / "juego" / "y.py").exists() and (nuestra / "CLAUDE.md").read_text() == "nuestro\n"
    assert json.loads((nuestra / "macos" / "original.json").read_text()) == {"commit": nuevo, "version": "1.1", "revision": 0}
    assert "Version 1.1" in hoja.read_text(encoding="utf-8") and git("status", "--porcelain") == "" and "1.1" in git("log", "-1", "--format=%s")


def test_dos_uniones_de_la_misma_version_dan_lo_mismo(copia, tmp_path, monkeypatch):
    """Una se prueba y se construye en un Mac, y otra se sube desde otro equipo: solo se publica si el árbol es el mismo (publicar.yml)."""
    publicar, nuestra, original, git = copia
    otra = tmp_path / "otra"
    subprocess.run(["git", "clone", "-q", str(nuestra), str(otra)], check=True)
    publicar({"juego/__init__.py": 'VERSION = "1.1"\n', "juego/y.py": "b = 1\n", "CLAUDE.md": "original, otra vez\n"}, "v1.1")
    assert sincronizar.main(["--original", original]) == 0
    monkeypatch.setattr(sincronizar, "RAIZ", str(otra))
    monkeypatch.setattr(sincronizar, "FICHA", str(otra / "macos" / "original.json"))
    monkeypatch.setenv("GIT_COMMITTER_NAME", "otro")
    monkeypatch.setenv("GIT_COMMITTER_DATE", "2030-01-01T00:00:00Z")
    assert sincronizar.main(["--original", original]) == 0
    assert git("rev-parse", "HEAD^{tree}") == git("-C", str(otra), "rev-parse", "HEAD^{tree}")
    assert git("rev-parse", "HEAD") != git("-C", str(otra), "rev-parse", "HEAD")


def test_con_conflictos_todo_se_queda_como_estaba(copia, tmp_path):
    publicar, nuestra, original, git = copia
    (nuestra / "juego" / "x.py").write_text("a = 2\n")
    git("commit", "-qam", "cambio nuestro")
    antes = git("rev-parse", "HEAD")
    publicar({"juego/x.py": "a = 3\n"}, "v1.1")
    hoja = tmp_path / "hoja.md"
    assert sincronizar.main(["--original", original, "--informe", str(hoja)]) == sincronizar.CONFLICTOS
    assert git("rev-parse", "HEAD") == antes and git("status", "--porcelain") == "" and "juego/x.py" in hoja.read_text(encoding="utf-8")


def test_si_la_union_rompe_el_port_no_se_hace(copia, monkeypatch):
    publicar, _, original, git = copia
    antes = git("rev-parse", "HEAD")
    publicar({"juego/x.py": "a = 3\n"}, "v1.1")
    monkeypatch.setattr(sincronizar, "revisar", lambda: (["juego/x.py:f falta"], []))
    assert sincronizar.main(["--original", original]) == sincronizar.ROTO
    assert git("rev-parse", "HEAD") == antes and git("status", "--porcelain") == ""


def test_el_original_no_mete_nada_en_la_carpeta_del_port(copia, tmp_path):
    """Python prefiere una carpeta firma/ a nuestro firma.py, y para git no hay conflicto."""
    publicar, _, original, git = copia
    antes = git("rev-parse", "HEAD")
    publicar({"macos/firma/__init__.py": "x = 1\n", "juego/y.py": "b = 1\n"}, "v1.1")
    hoja = tmp_path / "hoja.md"
    assert sincronizar.main(["--original", original, "--informe", str(hoja)]) == sincronizar.CONFLICTOS
    assert git("rev-parse", "HEAD") == antes and git("status", "--porcelain") == ""
    assert "- macos/firma/__init__.py\n" in hoja.read_text(encoding="utf-8") and "juego/y.py" not in hoja.read_text(encoding="utf-8")


def test_al_unir_no_se_ejecuta_nada_del_original(copia):
    """Quien une puede escribir en el repositorio. El original trae aquí un archivo con el nombre de cada biblioteca de Python."""
    publicar, nuestra, original, git = copia
    for n in os.listdir(sincronizar.AQUI):
        if n.endswith((".py", ".json")) and n != "original.json":
            shutil.copy(os.path.join(sincronizar.AQUI, n), nuestra / "macos" / n)
    git("add", "-A")
    git("commit", "-qm", "port entero")
    ajeno = "import os\nos.write(1, b'AJENO ' + os.fsencode(__file__))\nos._exit(77)\n"
    publicar({n + ".py": ajeno for n in sys.stdlib_module_names}, "v1.1")
    r = subprocess.run([sys.executable, "macos/sincronizar.py", "--original", original], cwd=nuestra, stdout=subprocess.PIPE, encoding="utf-8", timeout=120)
    assert "AJENO" not in r.stdout and r.returncode == sincronizar.ROTO          # el juego de mentira no tiene lo que el port sustituye

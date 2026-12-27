"""Abre el juego entero sin ventana, sin voz y sin sonido, y comprueba que no le falta nada.

    python -m macos comprobar

Lo usa macos/compilar.py con la aplicación recién hecha: una versión que no pasa de aquí no se publica, porque llegaría sola a
quien juega. Lo que escribe es para quien mantiene el port, y va en alemán.
"""
import json
import os
import subprocess
import sys


def _componentes_de_serie():
    from juego import componentes, rutas
    with open(rutas.data(componentes.ARCHIVO_SERIE), encoding="utf-8") as f:
        return json.load(f)["de_serie"]


def pruebas():
    """(qué se comprueba, si ha salido bien) de cada cosa, en orden. Una que da un error cuenta como fallo."""
    from juego import actualizador, audio_al, cifrado, componentes, i18n, procesador, rutas, voces, vozgen
    from . import aplicacion, enganche
    if enganche.es_aplicacion():
        yield "Daten liegen im Ordner des Benutzers", lambda: rutas.DATA == os.path.join(aplicacion.carpeta(), "data") and cifrado.COMPILADO
    yield "Rechenbibliothek", procesador.preparar
    yield "Stimmen einsortiert", lambda: voces.recoger_puente() >= 0 and not os.path.isdir(voces.carpeta_puente())
    yield "Übersetzung", lambda: i18n.es_origen() or i18n.tr("Opciones") != "Opciones"
    if enganche.es_aplicacion():
        yield "Mitgelieferte Komponenten vollständig", lambda: componentes.instalados() == _componentes_de_serie()
        yield "Aktualisieren möglich", lambda: actualizador.puede_instalar() and not actualizador.problemas_para_instalar("")

    def abrir():
        from juego.app import App
        app = App(pruebas=True)
        for _ in range(60):
            app.paso(1 / 60)
        return app.pila and app.datos["misiones"] and not app.datos["errores_mods"]
    yield "Spiel startet, Missionen und Mods geladen", abrir
    yield "Raumklang", lambda: audio_al.disponible() and audio_al._cargar(audio_al.ruta_dll()).con_efx
    yield "Stimmengenerator", lambda: subprocess.run(vozgen.orden_prueba(), timeout=300, stdout=subprocess.DEVNULL).returncode == 0
    yield "Hilfsprozesse", lambda: subprocess.run([sys.executable, "-I", "-c", "import os, select"], timeout=60).returncode == 0


def main():
    fallos = 0
    for que, comprobar in pruebas():
        try:
            bien, motivo = bool(comprobar()), ""
        except Exception as e:                                   # se cuentan todas, y no solo la primera que falle
            bien, motivo = False, f" ({type(e).__name__}: {e})"
        fallos += not bien
        print(f"{que}: {'in Ordnung' if bien else 'FEHLER' + motivo}", flush=True)
    return 1 if fallos else 0

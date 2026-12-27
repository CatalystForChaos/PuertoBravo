"""Construye «Puerto Bravo.app»: el juego con su Python, sus bibliotecas y sus datos, que no necesita nada más para funcionar.

    .venv/bin/python macos/compilar.py                  la deja en dist/mac
    .venv/bin/python macos/compilar.py --comprobar      y además la abre sin ventana ni sonido y comprueba que funciona

Los datos (mapas, misiones, sonidos, voces, música, documentos) no salen de este repositorio, sino del ZIP que el original
publica para Windows con esa misma versión, comprobado con su firma. Así son los mismos byte a byte: el mundo va firmado para
los servidores en línea, y los componentes llevan los números de la fuente del original.

Antes hay que haber ejecutado macos/preparar.sh, que baja el Python que se mete dentro y compila el sonido envolvente. Solo se
hace para Mac con chip de Apple. La firma es la mínima que pide macOS, sin identidad de Apple: la primera vez que se abre una
aplicación bajada con el navegador hay que permitirlo en los ajustes del sistema.
"""
import argparse
import os
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, RAIZ)
os.environ["PUERTOBRAVO_IDIOMA"] = "es"

from macos import REPOSITORIO, aplicacion, ficha, version          # noqa: E402
from macos.sincronizar import ORIGINAL                             # noqa: E402

PYTHON = os.path.join(AQUI, "bibliotecas", "python")
SALIDA = os.path.join(RAIZ, "dist", "mac")
APP = os.path.join(SALIDA, aplicacion.NOMBRE + ".app")
DESCARGAS = os.path.join(RAIZ, "build", "mac")
NO_VAN = ("pywin32", "accessible-output2", "wxpython", "cmake")          # de Windows, del editor de mods y de compilar
SOBRA_PYTHON = ("site-packages", "__pycache__", "test", "idlelib", "tkinter", "turtledemo", "ensurepip", "pydoc_data", "config-3.15-darwin")
SOBRA_PAQUETES = ("bin", "pygame/docs", "pygame/examples", "pygame/tests", "numpy/f2py", "numpy/_core/include")
LICENCIAS = ("LICENSE.txt", "LICENCIAS.txt", "LICENCIA_OpenAL_Soft.txt", "LICENCIA_Phonon_Gradium.txt")


def orden(*partes, **kw):
    subprocess.run([os.fspath(p) for p in partes], check=True, **kw)


def bajar_datos(numero):
    """El ZIP de esa versión del original, comprobado con su firma y su SHA-256. Si ya está, no se baja otra vez."""
    from juego import actualizador as A
    publicada = f"{ORIGINAL.removesuffix('.git')}/releases/download/v{numero}/version.json"
    info = A.comprobar("personalizada", publicada, claves=A.CLAVES_PUBLICAS, version_actual="0")
    if info.version != numero:
        raise SystemExit(f"{publicada} es de la versión {info.version}, no de la {numero}.")
    ruta = os.path.join(DESCARGAS, info.archivo)
    if not os.path.isfile(ruta) or A.sha256_de(ruta) != info.sha256:
        print(f"Bajando los datos del juego {numero}: {info.tamano >> 20} megas.", flush=True)
        A.descargar(info, DESCARGAS)
    return ruta


def poner_datos(ruta_zip, recursos):
    with zipfile.ZipFile(ruta_zip) as z:
        for m in z.infolist():
            if m.filename.startswith("data/") and not m.is_dir():
                z.extract(m, recursos)
            elif m.filename in LICENCIAS:
                z.extract(m, os.path.join(recursos, "licencias"))


def poner_python(recursos):
    """La biblioteca estándar y, al lado, los paquetes que usa el juego, con las mismas versiones que en requirements.txt."""
    origen, destino = os.path.join(PYTHON, "lib", "python3.15"), os.path.join(recursos, "python", "lib", "python3.15")
    if not os.path.isdir(origen):
        raise SystemExit("Falta el Python que se mete en la aplicación. Bórralo todo con «rm -rf .venv» y ejecuta macos/preparar.sh pruebas.")
    shutil.copytree(origen, destino, ignore=lambda carpeta, nombres: [n for n in nombres if n in SOBRA_PYTHON or n.startswith("_tkinter")])
    paquetes = os.path.join(destino, "site-packages")
    with tempfile.NamedTemporaryFile("w", suffix=".txt", encoding="utf-8") as lista:
        for ruta in (os.path.join(RAIZ, "requirements.txt"), os.path.join(AQUI, "requisitos.txt")):
            with open(ruta, encoding="utf-8") as f:
                lista.writelines(l for l in f if "==" in l and not l.lower().startswith(NO_VAN))
        lista.flush()
        orden(sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "--no-compile", "--only-binary=:all:",
              "--target", paquetes, "-r", lista.name)
    for rel in SOBRA_PAQUETES:
        shutil.rmtree(os.path.join(paquetes, rel), ignore_errors=True)


def poner_programa(recursos):
    """El código del juego y el del port. El editor va porque el juego lee sus esquemas (juego/campos_mods.py)."""
    lista = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "--", "main.py", "juego", "editor", "macos"],
                           cwd=RAIZ, check=True, capture_output=True, encoding="utf-8").stdout.splitlines()
    for rel in lista:
        if rel.endswith((".py", ".json")):
            destino = os.path.join(recursos, "programa", rel)
            os.makedirs(os.path.dirname(destino), exist_ok=True)
            shutil.copyfile(os.path.join(RAIZ, rel), destino)
    openal = os.path.join("macos", "bibliotecas", "libopenal.dylib")
    os.makedirs(os.path.dirname(os.path.join(recursos, "programa", openal)))
    shutil.copy2(os.path.join(RAIZ, openal), os.path.join(recursos, "programa", openal))


def compilar_modulos(recursos):
    """Los módulos, ya compilados: la aplicación no puede guardarlos dentro de sí misma al abrirse. No se comprueban con la fecha
    del código, que al descomprimir cambia, y llevan rutas relativas, para que las trazas no digan dónde está instalada."""
    orden(os.path.join(PYTHON, "bin", "python3"), "-m", "compileall", "-q", "-j", "0", "-o", "1", "--invalidation-mode", "unchecked-hash", "-s", recursos,
          os.path.join(recursos, "python"), os.path.join(recursos, "programa"), stdout=subprocess.DEVNULL)


def poner_lanzador(contents):
    marcos, programas = os.path.join(contents, "Frameworks"), os.path.join(contents, "MacOS")
    os.makedirs(marcos)
    os.makedirs(programas)
    biblioteca = shutil.copy2(os.path.join(PYTHON, "lib", "libpython3.15.dylib"), marcos)
    orden("clang", "-O2", "-Wall", "-Werror", "-arch", "arm64", "-mmacosx-version-min=11.0", "-I", os.path.join(PYTHON, "include", "python3.15"),
          os.path.join(AQUI, "lanzador.c"), biblioteca, "-Wl,-rpath,@executable_path/../Frameworks", "-o", os.path.join(programas, aplicacion.NOMBRE))


def macos_minimo(contents):
    """El macOS más antiguo en el que funciona todo lo que va dentro."""
    binarios = [os.path.join(b, n) for b, _, nombres in os.walk(contents) for n in nombres if n.endswith((".so", ".dylib"))]
    texto = subprocess.run(["otool", "-l", *binarios], check=True, capture_output=True, encoding="utf-8").stdout
    versiones = re.findall(r"^\s+minos ([\d.]+)$", texto, re.M) + re.findall(r"cmd LC_VERSION_MIN_MACOSX\n.*\n\s+version ([\d.]+)", texto)
    return max(versiones, key=lambda v: [int(x) for x in v.split(".")])


def escribir_ficha(contents):
    from juego import i18n
    info = {
        "CFBundleName": aplicacion.NOMBRE, "CFBundleDisplayName": aplicacion.NOMBRE, "CFBundleExecutable": aplicacion.NOMBRE,
        "CFBundleIdentifier": f"io.github.{REPOSITORIO.split('/')[0].lower()}.puertobravo", "CFBundlePackageType": "APPL",
        "CFBundleVersion": version(), "CFBundleShortVersionString": version(),
        "CFBundleDevelopmentRegion": "es", "CFBundleLocalizations": sorted(i18n.disponibles()),
        "LSMinimumSystemVersion": macos_minimo(contents), "LSApplicationCategoryType": "public.app-category.games",
        "NSHighResolutionCapable": True, "NSPrincipalClass": "NSApplication",
    }
    with open(os.path.join(contents, "Info.plist"), "wb") as f:
        plistlib.dump(info, f)


def firmar(app):
    """La firma sin identidad («-»). Los chips de Apple no ejecutan nada sin firmar, y con ella macOS deja permitir la aplicación."""
    orden("codesign", "--force", "--sign", "-", os.path.join(app, "Contents", "Frameworks", "libpython3.15.dylib"), stderr=subprocess.DEVNULL)
    orden("codesign", "--force", "--sign", "-", app, stderr=subprocess.DEVNULL)
    orden("codesign", "--verify", "--strict", app)


def compilar():
    shutil.rmtree(APP, ignore_errors=True)
    contents = os.path.join(APP, "Contents")
    recursos = os.path.join(contents, "Resources")
    poner_datos(bajar_datos(ficha()["version"]), recursos)
    print("Datos puestos. Preparando el programa.", flush=True)
    poner_python(recursos)
    poner_programa(recursos)
    compilar_modulos(recursos)
    poner_lanzador(contents)
    escribir_ficha(contents)
    firmar(APP)
    print(f"Lista: {APP}, versión {version()}", flush=True)


def comprobar():
    """Abre la aplicación recién hecha en una carpeta personal vacía, como en un Mac que no la ha tenido nunca."""
    with tempfile.TemporaryDirectory() as casa:
        entorno = dict(os.environ, HOME=casa, SDL_VIDEODRIVER="dummy", PUERTOBRAVO_IDIOMA="de")
        orden(os.path.join(APP, "Contents", "MacOS", aplicacion.NOMBRE), "comprobar", env=entorno, timeout=600)


def main():
    p = argparse.ArgumentParser(description="Construye Puerto Bravo.app")
    p.add_argument("--comprobar", action="store_true")
    p.add_argument("--solo-comprobar", action="store_true", help="la que ya está hecha")
    a = p.parse_args()
    if not a.solo_comprobar:
        compilar()
    if a.comprobar or a.solo_comprobar:
        comprobar()


if __name__ == "__main__":
    main()

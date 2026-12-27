"""Une la última versión publicada del juego original con el port del Mac.

Se sigue a sus versiones y no a su rama: entre una y otra hay decenas de commits a medio hacer, y lo que se une aquí llega solo
a quien juega. El port no cambia ningún archivo del original, así que la unión casi nunca da conflictos. Lo que sí puede pasar
es que el original cambie algo que el port sustituye: eso lo mira macos/revisar.py, y va en el informe.

    .venv/bin/python macos/sincronizar.py --mirar              ¿hay versión nueva? Escribe «commit=...», vacío si no la hay
    .venv/bin/python macos/sincronizar.py                      la une en la rama en la que estás y hace el commit
    .venv/bin/python macos/sincronizar.py --informe hoja.md    y además escribe el informe
    .venv/bin/python macos/sincronizar.py --rama main          para probar lo que viene: une el último commit, no la versión

Sale con 0 si ha ido bien o no había nada nuevo, con 3 si hay conflictos y con 4 si la unión rompe el port. En esos dos casos
deja la rama como estaba. Para unir hace falta el Python del juego, que tiene que saber leer su código. Lo usa
.github/workflows/sincronizar.yml dos veces al día. El informe es para quien mantiene el port, y por eso va en alemán.
"""
import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
ORIGINAL = "https://github.com/hxebolax/PuertoBravo.git"
VERSION = re.compile(r"refs/tags/v(\d+(?:\.\d+)+)(?:\^\{\})?")
FICHA = os.path.join(AQUI, "original.json")          # de qué versión del original parte esta copia (macos/__init__.py)
MANDA_LO_NUESTRO = ("CLAUDE.md",)                    # si chocan, se queda lo nuestro: son notas de trabajo, no del juego

BIEN, CONFLICTOS, ROTO = 0, 3, 4


def git(*orden, falla=True):
    r = subprocess.run(("git",) + orden, cwd=RAIZ, stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8")
    if falla and r.returncode:
        raise SystemExit(f"git {' '.join(orden[:2])}: {r.stderr.strip()}")
    return r.stdout.strip() if falla else r


def ficha():
    with open(FICHA, encoding="utf-8") as f:
        return json.load(f)


def ultima_version(direccion):
    """El commit de la última versión publicada. Una etiqueta con su propio texto sale dos veces, y la segunda (^{}) es el commit."""
    versiones = {}
    for linea in git("ls-remote", "--tags", direccion).splitlines():
        commit, nombre = linea.split("\t")
        m = VERSION.fullmatch(nombre)
        if m:
            versiones[tuple(int(n) for n in m.group(1).split("."))] = commit
    return versiones[max(versiones)]


def ultimo_de_la_rama(direccion, rama):
    return git("ls-remote", direccion, "refs/heads/" + rama).split()[0]


def version_en(commit):
    m = re.search(r'^VERSION = "([\d.]+)"', git("show", commit + ":juego/__init__.py"), re.M)
    return m.group(1) if m else "?"


def unir(commit):
    """Une ese commit sin confirmarlo todavía. Devuelve los archivos que hay que resolver a mano: los que tienen conflictos y los que
    el original trae a macos/, que es nuestra. De ella salen los programas que tienen la clave o pueden escribir en el repositorio."""
    r = git("merge", "--no-ff", "--no-commit", commit, falla=False)
    chocan = [n for n in git("diff", "--name-only", "--diff-filter=U").splitlines() if n]
    if r.returncode and not chocan:
        raise SystemExit("git merge: " + (r.stderr.strip() or r.stdout.strip()))
    for n in [n for n in chocan if n in MANDA_LO_NUESTRO]:
        git("checkout", "--ours", "--", n)
        git("add", "--", n)
        chocan.remove(n)
    return sorted({*chocan, *git("diff", "--cached", "--name-only", "HEAD", "--", "macos").splitlines()})


def deshacer():
    git("merge", "--abort")


def revisar():
    """Lo que dice macos/revisar.py del original ya unido: (graves, avisos).

    El port se carga por su ruta, sin poner la carpeta del juego en sys.path: un archivo del original con el nombre de una biblioteca
    de Python, aunque sea de las que solo hay en Windows, se ejecutaría aquí, y quien une puede escribir en el repositorio."""
    if "macos" not in sys.modules:
        spec = importlib.util.spec_from_file_location("macos", os.path.join(AQUI, "__init__.py"))
        sys.modules["macos"] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules["macos"])
    from macos import revisar as r
    return r.comparar(r.original(RAIZ), r.cambios_del_port(), r.leer_revisado())


def informe(resultado, version, commit, commits, conflictos=(), graves=(), avisos=()):
    def lista(titulo, cosas):
        return ["", "## " + titulo, ""] + ["- " + c for c in cosas] if cosas else []
    hojas = ["# Übernahme aus dem Original", "", f"- Ergebnis: {resultado}", f"- Original: Version {version}, Commit {commit[:12]}",
             f"- Neue Commits im Original: {commits}"]
    hojas += lista("Dateien mit Konflikten", conflictos)
    hojas += lista("Schwerwiegend: Damit läuft der Mac-Port nicht", graves)
    hojas += lista("Bitte prüfen", avisos)
    if graves or avisos:
        hojas += ["", "Wenn alles geprüft ist, `python macos/revisar.py --aceptar` ausführen und die geänderte `macos/revisado.json` einchecken."]
    return "\n".join(hojas) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description="Une la última versión del juego original con el port del Mac.")
    p.add_argument("--mirar", action="store_true")
    p.add_argument("--original", default=ORIGINAL)
    p.add_argument("--rama", default="", help="une el último commit de esta rama en lugar de la última versión")
    p.add_argument("--commit", default="", help="une este commit en lugar de la última versión")
    p.add_argument("--informe", default="")
    a = p.parse_args(argv)

    commit = a.commit or (ultimo_de_la_rama(a.original, a.rama) if a.rama else ultima_version(a.original))
    if a.mirar:
        print("commit=" + ("" if commit == ficha()["commit"] else commit))
        return BIEN
    if git("status", "--porcelain", "--untracked-files=no"):
        raise SystemExit("Es gibt noch nicht eingecheckte Änderungen. Erst einchecken oder zurücknehmen, dann übernehmen.")
    git("fetch", "--quiet", "--no-tags", a.original, commit)
    if git("merge-base", "--is-ancestor", commit, "HEAD", falla=False).returncode == 0:
        print("Nichts Neues im Original.")
        return BIEN

    version = version_en(commit)
    commits = git("rev-list", "--count", "HEAD.." + commit)
    conflictos, graves, avisos = unir(commit), [], []
    if conflictos:
        resultado, salida = "Konflikte, bitte von Hand übernehmen", CONFLICTOS
    else:
        graves, avisos = revisar()
        resultado, salida = ("Der Mac-Port muss zuerst angepasst werden", ROTO) if graves else ("übernommen", BIEN)
    texto = informe(resultado, version, commit, commits, conflictos, graves, avisos)
    if salida == BIEN:
        with open(FICHA, "w", encoding="utf-8", newline="\n") as f:
            json.dump({"commit": commit, "version": version, "revision": 0}, f, indent=1)
            f.write("\n")
        git("add", "--", FICHA)
        git("commit", "--quiet", "-m", f"Une la {version} del juego original (hxebolax/PuertoBravo@{commit[:12]})")
    else:
        deshacer()
    if a.informe:
        with open(a.informe, "w", encoding="utf-8", newline="\n") as f:
            f.write(texto)
    print(texto)
    return salida


if __name__ == "__main__":
    sys.exit(main())

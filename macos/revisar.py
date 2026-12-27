"""Mira si el juego original sigue siendo el que el port del Mac conoce. No abre el juego ni necesita sus bibliotecas.

El port no toca los archivos del original, así que unirse con él casi nunca da conflictos; pero una unión sin conflictos
puede dejar el Mac peor sin que nadie lo note. Esto lo encuentra:

- grave: el original ya no tiene una función que el port sustituye, o le ha cambiado los parámetros;
- aviso: una función que el port sustituye ha cambiado por dentro (puede traer algo que en el Mac falta);
- aviso: hay código nuevo o cambiado que solo vale para Windows y que nadie ha mirado todavía.

Lo ya mirado está en macos/revisado.json, con la huella de cada función. Los avisos son para quien mantiene el port, y por
eso van en alemán.

    python macos/revisar.py                      lo que hay que mirar; sale con 2 si es grave, con 1 si solo hay avisos
    python macos/revisar.py --aceptar            da por mirado lo que hay ahora y lo guarda
    python macos/revisar.py --raiz carpeta       revisa otra copia del juego
"""
import argparse
import ast
import hashlib
import io
import json
import os
import re
import sys
import tokenize

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
REVISADO = os.path.join(AQUI, "revisado.json")
CARPETAS = ("juego", "editor", "panel_servidor", "servidor")
SUELTOS = ("main.py", "editor_mods.py", "servidor_main.py", "servidor_panel.py")
MODULO = "(al cargar)"                       # el código de un archivo que no está dentro de ninguna función

NOMBRES = {"windll", "WinDLL", "oledll", "OleDLL", "WINFUNCTYPE", "wintypes", "startfile", "WasapiSettings", "STARTUPINFO", "GetLastError"}
MODULOS = ("win32", "pywintypes", "pythoncom", "winreg", "msvcrt", "winsound", "comtypes", "accessible_output2")
SISTEMA = {("os", "name"), ("sys", "platform"), ("platform", "system"), ("platform", "win32_ver")}
EN_TEXTO = re.compile(r"\.(exe|bat|dll|cmd)\b|\bWASAPI\b|\b(LOCAL)?APPDATA\b|\bSystemRoot\b", re.I)


def archivos(raiz):
    for n in SUELTOS:
        if os.path.isfile(os.path.join(raiz, n)):
            yield n
    for c in CARPETAS:
        for base, dirs, nombres in os.walk(os.path.join(raiz, c)):
            dirs[:] = sorted(d for d in dirs if d != "__pycache__")
            for n in sorted(nombres):
                if n.endswith(".py"):
                    yield os.path.relpath(os.path.join(base, n), raiz).replace(os.sep, "/")


def _sin_explicacion(nodo):
    """El código de una función o de un archivo, sin su texto de explicación: cambiar ese texto no cambia lo que hace."""
    cuerpo = nodo.body
    if cuerpo and isinstance(cuerpo[0], ast.Expr) and isinstance(cuerpo[0].value, ast.Constant) and isinstance(cuerpo[0].value.value, str):
        return cuerpo[1:]
    return cuerpo


def huella(texto, nodo):
    """La huella de lo que hace una función: no cambia con los comentarios, los espacios ni su explicación."""
    lineas = texto.splitlines(keepends=True)
    trozos = [ast.unparse(nodo.args)] if hasattr(nodo, "args") else []
    for n in _sin_explicacion(nodo):
        codigo = "".join(lineas[n.lineno - 1:n.end_lineno])
        try:
            fichas = tokenize.generate_tokens(io.StringIO("if 1:\n" + codigo if codigo[:1].isspace() else codigo).readline)
            trozos += [f.string for f in fichas if f.string.strip() and f.type != tokenize.COMMENT]
        except (tokenize.TokenError, IndentationError):
            trozos.append(codigo)
    return hashlib.sha256("\0".join(trozos).encode("utf-8")).hexdigest()[:16]


def marcas(nodos):
    """Lo que en ese código solo tiene sentido en Windows. Lo que se dice al jugador, dentro de tr(), no cuenta."""
    vistas = set()

    def mirar(n):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "tr":
            return
        if isinstance(n, ast.Attribute):
            if n.attr in NOMBRES:
                vistas.add(n.attr)
            elif isinstance(n.value, ast.Name) and (n.value.id, n.attr) in SISTEMA:
                vistas.add(f"{n.value.id}.{n.attr}")
        elif isinstance(n, ast.Name) and n.id in NOMBRES:
            vistas.add(n.id)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            for nombre in [a.name for a in n.names] + [getattr(n, "module", None) or ""]:
                if nombre.startswith(MODULOS) or nombre in NOMBRES:
                    vistas.add(nombre)
        elif isinstance(n, ast.Constant) and isinstance(n.value, str):
            m = EN_TEXTO.search(n.value)
            if m:
                vistas.add("«" + m.group(0) + "»")
        for hijo in ast.iter_child_nodes(n):
            mirar(hijo)
    for n in nodos:
        mirar(n)
    return sorted(vistas)


FUNCIONES = (ast.FunctionDef, ast.AsyncFunctionDef)


def partes(arbol):
    """(nombre, nodo, código) de cada función y método de un archivo y, aparte, de lo que se ejecuta al cargarlo."""
    def recorrer(cuerpo, prefijo):
        for n in cuerpo:
            if isinstance(n, FUNCIONES):
                yield prefijo + n.name, n, n.decorator_list + n.args.defaults + _sin_explicacion(n)
            elif isinstance(n, ast.ClassDef):
                yield from recorrer(n.body, prefijo + n.name + ".")
    yield from recorrer(arbol.body, "")
    suelto = ast.Module([n for n in _sin_explicacion(arbol) if not isinstance(n, FUNCIONES + (ast.ClassDef,))], [])
    yield MODULO, suelto, suelto.body


def _parametros(nodo):
    a = nodo.args
    return {"nombres": [x.arg for x in a.posonlyargs + a.args], "sin_valor": len(a.posonlyargs + a.args) - len(a.defaults),
            "solo_nombre": [x.arg for x in a.kwonlyargs], "varios": bool(a.vararg), "sueltos": bool(a.kwarg)}


def original(raiz):
    """Lo que hay ahora en el juego: {"juego/x.py:funcion": {"huella", "marcas", "parametros"}}."""
    todo = {}
    for ruta in archivos(raiz):
        with open(os.path.join(raiz, ruta), encoding="utf-8") as f:
            texto = f.read()
        arbol = ast.parse(texto)
        for nombre, nodo, codigo in partes(arbol):
            todo[f"{ruta}:{nombre}"] = {"nodo": nodo, "texto": texto, "marcas": marcas(codigo),
                                        "parametros": _parametros(nodo) if isinstance(nodo, FUNCIONES) else None}
        for n in arbol.body:                                      # los valores sueltos que el port cambia con pon()
            for destino in n.targets if isinstance(n, ast.Assign) else ():
                if isinstance(destino, ast.Name):
                    todo.setdefault(f"{ruta}:{destino.id}", {"nodo": ast.Module([n], []), "texto": texto, "marcas": [], "parametros": None})
    return todo


def cambios_del_port():
    """Lo que el port sustituye en el juego, {"juego/x.py:funcion": Cambio}. No abre nada: solo carga los módulos de macos/."""
    if "macos" not in sys.modules:
        sys.path.insert(0, RAIZ)
    import macos
    from macos import enganche
    macos.preparar()
    propios = {}
    for c in enganche.CAMBIOS:
        ruta = c.modulo + "/__init__.py" if c.modulo in CARPETAS else c.modulo.replace(".", "/") + ".py"
        if ruta.startswith(tuple(x + "/" for x in CARPETAS)) or ruta in SUELTOS:
            propios[f"{ruta}:{c.nombre}"] = c
    return propios


def _caben(parametros, cambio):
    """¿Admite la función del port las mismas llamadas que la original?"""
    import inspect
    if cambio.tipo in ("pon", "al_cargar") or parametros is None:
        return True
    firma = list(inspect.signature(cambio.nuevo).parameters.values())
    if cambio.tipo == "envuelve":
        firma = firma[1:]
    if any(p.kind is p.VAR_KEYWORD for p in firma) and any(p.kind is p.VAR_POSITIONAL for p in firma):
        return True
    nombres = [p.name for p in firma if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)]
    obligados = [p.name for p in firma if p.default is p.empty and p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD, p.KEYWORD_ONLY)]
    originales = parametros["nombres"] + parametros["solo_nombre"]
    return nombres[:len(parametros["nombres"])] == parametros["nombres"] and set(originales) <= {p.name for p in firma} and set(obligados) <= set(originales)


def leer_revisado(ruta=REVISADO):
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def comparar(hay, propios, revisado):
    """(graves, avisos): frases para quien mantiene el port."""
    graves, avisos = [], []
    for donde, cambio in sorted(propios.items()):
        o = hay.get(donde)
        if o is None:
            graves.append(f"{donde}: gibt es im Original nicht mehr. Der Mac-Port ersetzt es in {getattr(cambio.nuevo, '__module__', None) or 'macos'}.")
        elif not _caben(o["parametros"], cambio):
            graves.append(f"{donde}: hat im Original andere Parameter als der Ersatz im Mac-Port.")
        elif revisado.get(donde, {}).get("huella") != huella(o["texto"], o["nodo"]):
            avisos.append(f"{donde}: " + ("wurde im Original geändert. Prüfen, ob der Ersatz im Mac-Port angepasst werden muss." if donde in revisado
                                          else "wird vom Mac-Port ersetzt, ist aber noch nicht als geprüft eingetragen."))
    for donde, o in sorted(hay.items()):
        if donde in propios or not o["marcas"]:
            continue
        visto = revisado.get(donde)
        if visto is None:
            avisos.append(f"{donde}: neuer Code nur für Windows ({', '.join(o['marcas'])}). Prüfen, was auf dem Mac passiert.")
        elif visto["huella"] != huella(o["texto"], o["nodo"]):
            avisos.append(f"{donde}: Code mit Windows-Teilen wurde geändert ({', '.join(o['marcas'])}). Prüfen, ob er auf dem Mac noch geht.")
    return graves, avisos


def aceptar(hay, propios, revisado):
    """Lo mirado, al día: conserva las notas y deja fuera lo que ya no existe o ya no tiene nada de Windows."""
    nuevo = {}
    for donde, o in sorted(hay.items()):
        if donde in propios:
            nuevo[donde] = {"huella": huella(o["texto"], o["nodo"]), "en_mac": "cambiada"}
        elif o["marcas"]:
            viejo = revisado.get(donde, {})
            nuevo[donde] = {"huella": huella(o["texto"], o["nodo"]), "en_mac": viejo.get("en_mac", "sin mirar"), "marcas": o["marcas"]}
            if viejo.get("nota"):
                nuevo[donde]["nota"] = viejo["nota"]
    return nuevo


def main(argv=None):
    p = argparse.ArgumentParser(description="Compara el juego original con lo que conoce el port del Mac.")
    p.add_argument("--raiz", default=RAIZ)
    p.add_argument("--aceptar", action="store_true")
    a = p.parse_args(argv)
    hay, propios, revisado = original(a.raiz), cambios_del_port(), leer_revisado()
    graves, avisos = comparar(hay, propios, revisado)
    if a.aceptar:
        if graves:
            print("\n".join(graves))
            print("Das muss zuerst im Mac-Port behoben werden, es lässt sich nicht als geprüft eintragen.")
            return 2
        with open(REVISADO, "w", encoding="utf-8", newline="\n") as f:
            json.dump(aceptar(hay, propios, revisado), f, ensure_ascii=False, indent=1)
            f.write("\n")
        print(f"{len(avisos)} Stellen als geprüft eingetragen.")
        return 0
    if graves:
        print(f"Schwerwiegend, {len(graves)}. So läuft der Mac-Port nicht:")
        print("\n".join("- " + g for g in graves))
    if avisos:
        print(f"Zu prüfen, {len(avisos)}:")
        print("\n".join("- " + v for v in avisos))
    if not graves and not avisos:
        print("Alles bekannt: Das Original passt zum Mac-Port.")
    return 2 if graves else 1 if avisos else 0


if __name__ == "__main__":
    sys.exit(main())

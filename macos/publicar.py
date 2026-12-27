"""Lo que se publica de esta edición: la aplicación en un ZIP, los paquetes con solo lo que cambia y version.json, firmado.

    .venv/bin/python macos/publicar.py preparar        con la aplicación ya hecha (macos/compilar.py), lo deja en dist/publicar
    python3 macos/publicar.py firmar dist/publicar     comprueba los archivos y firma version.json
    python3 macos/publicar.py clave                    crea la clave de firma, una sola vez, y dice la pública

Lo hace .github/workflows/publicar.yml, en dos equipos distintos. «preparar» ejecuta código del original y no tiene la clave.
«firmar» tiene la clave y solo ejecuta esto y macos/firma.py, que es una copia nuestra de juego/ed25519.py justo por eso.

La clave privada está en herramientas/claves, que no va al repositorio, y en el secreto CLAVE_DE_FIRMA de GitHub. Hay que
guardar una copia en otro sitio: sin ella, las aplicaciones ya repartidas no aceptan más versiones.
"""
import base64
import datetime
import hashlib
import json
import os
import sys
import zipfile

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, RAIZ)

from macos import CLAVE_PUBLICA, REPOSITORIO, ficha, firma, version          # noqa: E402

APP = os.path.join(RAIZ, "dist", "mac", "Puerto Bravo.app")
SALIDA = os.path.join(RAIZ, "dist", "publicar")
PRIVADA = os.path.join(RAIZ, "herramientas", "claves", "firma_mac.key")
ETIQUETA = "mac-v"                    # para no confundirlas con las del original, que son v1.8.10
CUANTAS = 5                           # desde cuántas versiones anteriores se puede actualizar solo con lo que cambia
PARTE_MAXIMA = 0.6                    # un paquete que ocupa más de esta parte del ZIP completo no compensa
YA_COMPRIMIDO = (".ogg", ".mp3", ".flac", ".gguf", ".png", ".jpg")


def huella(ruta):
    with open(ruta, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


# ------------------------------------------------------------------ preparar
def comprimir(app, destino):
    """El ZIP completo, con los permisos de cada archivo, que el Finder respeta al abrirlo. Devuelve {ruta: [tamaño, SHA-256]}."""
    raiz, r = os.path.dirname(app), {}
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for base, dirs, nombres in os.walk(app):
            dirs.sort()
            for n in sorted(nombres):
                ruta = os.path.join(base, n)
                rel = os.path.relpath(ruta, raiz)
                z.write(ruta, rel, zipfile.ZIP_STORED if n.lower().endswith(YA_COMPRIMIDO) else None)
                r[rel] = [os.path.getsize(ruta), huella(ruta)]
    return r


def contenido(archivo):
    """{ruta: (tamaño, CRC)} de un ZIP, solo con su índice. Basta para saber qué ha cambiado: el juego lo comprueba luego todo
    con su SHA-256 y, si algo no cuadra, trae ese archivo del ZIP completo (juego/actualizacion_cambios.py)."""
    with zipfile.ZipFile(archivo) as z:
        return {m.filename: (m.file_size, m.CRC) for m in z.infolist()}


def paquete_de_cambios(antes, completo, destino, desde, a, archivos):
    """El paquete para pasar de una versión a otra, como los del original (herramientas/paquete_cambios.py). Devuelve lo que ocupa abierto."""
    from juego import actualizacion_cambios as C
    from macos import aplicacion
    trae = [r for r, c in contenido(completo).items() if antes.get(r) != c or r == aplicacion.PROGRAMA]
    with zipfile.ZipFile(completo) as origen, zipfile.ZipFile(destino, "w") as z:
        for r in trae:
            m = origen.getinfo(r)
            z.writestr(m, origen.read(m), compress_type=m.compress_type)
        z.writestr(C.LISTA, json.dumps({"desde": desde, "a": a, "archivos": archivos, "trae": trae}, ensure_ascii=False, separators=(",", ":")), zipfile.ZIP_DEFLATED)
    return sum(archivos[r][0] for r in trae)


def publicadas():
    """[(versión, índice de su ZIP)] de las últimas que hemos publicado, de la más nueva a la más antigua. De cada ZIP solo se baja el índice."""
    import io
    import subprocess
    from types import SimpleNamespace
    from juego import actualizacion_cambios as C, actualizador as A
    pagina = f"https://github.com/{REPOSITORIO}"
    etiquetas = subprocess.run(["git", "ls-remote", "--tags", "--refs", pagina, f"refs/tags/{ETIQUETA}*"], check=True, capture_output=True, encoding="utf-8").stdout
    versiones = sorted((l.rsplit(ETIQUETA, 1)[1] for l in etiquetas.splitlines()), key=A.clave_version, reverse=True)
    r = []
    for v in [v for v in versiones if A.es_mas_nueva(version(), v)][:CUANTAS]:
        with A.abrir_red(f"{pagina}/releases/download/{ETIQUETA}{v}/version.json") as f:
            m = json.load(f)
        remoto = C._Remoto(SimpleNamespace(tamano=m["size"], urls=[m["url"]]), A.abrir_red)
        r.append((v, contenido(io.BufferedReader(remoto, 1 << 20))))
    return r


def notas(manifiesto):
    """Las de la página de la versión. Lo primero, qué hay que bajar: la página de GitHub enseña también los demás archivos."""
    from herramientas import publicar as P
    archivo, macos = manifiesto["file"], manifiesto["macos"]
    hojas = [f"- Deutsch: `{archivo}` herunterladen. Für Macs mit Apple Chip, ab macOS {macos}. [Anleitung](https://github.com/{REPOSITORIO}#deutsch)\n"
             f"- English: download `{archivo}`. For Macs with Apple silicon, macOS {macos} or later. [Instructions](https://github.com/{REPOSITORIO}#english)\n"
             f"- Español: baja `{archivo}`. Para Mac con chip de Apple y macOS {macos} o posterior. [Instrucciones](https://github.com/{REPOSITORIO}#español)"]
    titulos = {"de": "Neu in der Mac-Fassung", "en": "New in the Mac edition", "es": "Cambios en la edición para Mac"}
    hojas += [f"## {titulos[c]}\n\n{t}" for c, t in manifiesto["novedades_mac"].items() if c in titulos]
    return "\n\n".join(hojas + [P.notas_github()]) + "\n"


def preparar(app=APP, salida=SALIDA, anteriores=None):
    """Deja en `salida` todo lo que se publica, con version.json todavía sin firmar."""
    import plistlib
    import shutil
    from herramientas import publicar as P
    shutil.rmtree(salida, ignore_errors=True)                 # se publica todo lo que haya: nada de otra versión
    os.makedirs(salida)
    a, url = version(), f"https://github.com/{REPOSITORIO}/releases/download/{ETIQUETA}{version()}/"

    def entrada(nombre, **mas):
        ruta = os.path.join(salida, nombre)
        return {"file": nombre, "sha256": huella(ruta), "size": os.path.getsize(ruta), "url": url + nombre, "espejos": {"github": url + nombre}, **mas}
    completo = f"PuertoBravo-Mac_v{a}.zip"
    archivos = comprimir(app, os.path.join(salida, completo))
    parches = []
    for desde, antes in publicadas() if anteriores is None else anteriores:
        nombre = f"Cambios_de_{desde}_a_{a}.zip"
        ruta = os.path.join(salida, nombre)
        abierto = paquete_de_cambios(antes, os.path.join(salida, completo), ruta, desde, a, archivos)
        if os.path.getsize(ruta) > PARTE_MAXIMA * os.path.getsize(os.path.join(salida, completo)):
            os.remove(ruta)
            continue
        parches.append(entrada(nombre, desde=desde, extraido=abierto))
        print(f"Desde la {desde}: {parches[-1]['size'] >> 20} megas", flush=True)
    with open(os.path.join(AQUI, "novedades.json"), encoding="utf-8") as f:
        nuestras = json.load(f).get(a, {})
    with open(os.path.join(app, "Contents", "Info.plist"), "rb") as f:
        macos = plistlib.load(f)["LSMinimumSystemVersion"]
    manifiesto = {"version": a, "original": ficha()["version"], **entrada(completo), "parches": parches, "macos": macos,
                  "fecha": datetime.date.today().isoformat(), "novedades": P.novedades(), "novedades_mac": nuestras,
                  "novedades_por_idioma": {c: P.novedades(c) for c in P.idiomas_con_novedades()}}
    escribir(salida, manifiesto)
    with open(os.path.join(salida, "notas.md"), "w", encoding="utf-8") as f:
        f.write(notas(manifiesto))
    print(f"Versión {a}: {manifiesto['size'] >> 20} megas, {len(archivos)} archivos", flush=True)
    return manifiesto


def escribir(carpeta, manifiesto):
    with open(os.path.join(carpeta, "version.json"), "w", encoding="utf-8") as f:
        json.dump(manifiesto, f, ensure_ascii=False, indent=1)


# ------------------------------------------------------------------ firmar
def clave_privada():
    escrita = os.environ.get("CLAVE_DE_FIRMA", "").strip()
    if not escrita:
        with open(PRIVADA, encoding="ascii") as f:
            escrita = f.read().strip()
    return bytes.fromhex(escrita)


def firmar(carpeta, semilla=None, publica=CLAVE_PUBLICA):
    """Firma version.json como espera el juego (juego/actualizador.py, serializar_canonico), si los archivos son los que dice."""
    semilla = semilla or clave_privada()
    if firma.publica(semilla).hex() != publica:
        raise SystemExit("Der geheime Schlüssel passt nicht zu CLAVE_PUBLICA in macos/__init__.py.")
    with open(os.path.join(carpeta, "version.json"), encoding="utf-8") as f:
        manifiesto = json.load(f)
    if manifiesto["version"] != version():
        raise SystemExit(f"version.json gehört zu Version {manifiesto['version']}, dieser Stand ist {version()}.")
    for e in [manifiesto, *manifiesto["parches"]]:
        ruta = os.path.join(carpeta, os.path.basename(e["file"]))
        if os.path.getsize(ruta) != e["size"] or huella(ruta) != e["sha256"]:
            raise SystemExit(f"{e['file']} ist nicht die Datei, die in version.json steht.")
    manifiesto.pop("firma_ed25519", None)
    mensaje = json.dumps(manifiesto, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    manifiesto["firma_ed25519"] = base64.b64encode(firma.firmar(semilla, mensaje)).decode("ascii")
    escribir(carpeta, manifiesto)
    print(f"Version {manifiesto['version']} ist signiert.")


def crear_clave():
    if os.path.exists(PRIVADA):
        raise SystemExit(f"Den Schlüssel gibt es schon: {PRIVADA}. Er wird nicht überschrieben.")
    os.makedirs(os.path.dirname(PRIVADA), exist_ok=True)
    semilla = os.urandom(32)
    with open(os.open(PRIVADA, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="ascii") as f:
        f.write(semilla.hex() + "\n")
    print("Öffentlicher Schlüssel, für CLAVE_PUBLICA in macos/__init__.py: " + firma.publica(semilla).hex())


if __name__ == "__main__":
    que = sys.argv[1] if len(sys.argv) > 1 else ""
    if que == "preparar":
        preparar()
    elif que == "firmar" and len(sys.argv) > 2:
        firmar(sys.argv[2])
    elif que == "clave":
        crear_clave()
    else:
        sys.exit(__doc__)

#!/bin/bash
# Prepara esta copia del juego para jugar en el Mac: Python 3.15, las bibliotecas y el sonido envolvente. No instala nada
# fuera de la carpeta del juego ni pide la contraseña. Se puede repetir: solo hace lo que falte.
#
#   macos/preparar.sh              para jugar
#   macos/preparar.sh pruebas      y además lo que hace falta para pasar las pruebas y compilar
set -euo pipefail

PYTHON=3.15.3
LOTE=20261215                  # https://github.com/astral-sh/python-build-standalone/releases
case "$(uname -m)" in
    arm64)  chip=aarch64; huella=84b278fa787bc1df60ca98b94e717170ac663718e63e0babaa5777d152578646 ;;
    x86_64) chip=x86_64;  huella=db6b7cd50c3ef04829f2d188d1ca78c4c3a5779f3dc9818229d83d08686ad198 ;;
    *) echo "Este Mac no tiene un procesador conocido: $(uname -m)" >&2; exit 1 ;;
esac

cd "$(dirname "$0")/.."
propio=macos/bibliotecas

if [ ! -x .venv/bin/python ]; then
    if [ ! -x "$propio/python/bin/python3" ]; then
        echo "Descargando Python $PYTHON, 25 megas."
        mkdir -p "$propio"
        paquete="cpython-$PYTHON+$LOTE-$chip-apple-darwin-install_only_stripped.tar.gz"
        curl --fail --silent --show-error --location --output "$propio/python.tar.gz" \
            "https://github.com/astral-sh/python-build-standalone/releases/download/$LOTE/${paquete/+/%2B}"
        echo "$huella  $propio/python.tar.gz" | shasum -a 256 --check --quiet
        tar xzf "$propio/python.tar.gz" -C "$propio"
        rm "$propio/python.tar.gz"
    fi
    "$propio/python/bin/python3" -m venv .venv
fi

echo "Instalando las bibliotecas."
lista="$(mktemp)"
trap 'rm -f "$lista"' EXIT
# Las del juego y las del Mac. pywin32 solo existe para Windows; accessible-output2 no habla en el Mac, pero la usan las pruebas.
grep -hvE '^(-r|pywin32)' requirements.txt $([ "${1:-}" = pruebas ] && echo requirements-dev.txt) macos/requisitos.txt > "$lista"
.venv/bin/python -m pip install --disable-pip-version-check --quiet --only-binary=:all: -r "$lista"

if [ ! -f "$propio/libopenal.dylib" ]; then
    if xcode-select -p > /dev/null 2>&1; then
        echo "Compilando el sonido envolvente. Tarda unos dos minutos."
        macos/compilar_openal.sh
    else
        echo "El sonido envolvente no está: para compilarlo, instala antes las herramientas de Apple con xcode-select --install"
        echo "y repite esta orden. Mientras tanto se juega con el motor de sonido clásico."
    fi
fi
echo "Listo. Para jugar, abre jugar.command."

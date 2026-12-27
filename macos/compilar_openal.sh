#!/bin/bash
# Compila OpenAL Soft, la biblioteca del sonido envolvente (juego/audio_al.py), para Mac con chip de Apple y con Intel.
#
# Es la misma versión que lleva el juego de Windows (terceros/LEEME.md). Se baja el código fuente de la página del proyecto,
# se comprueba su huella y se compila sin cambios. Licencia GNU LGPL 2: terceros/openal_soft/LICENCIA_OpenAL_Soft.txt.
#
# Uso: macos/compilar_openal.sh [archivo de salida]
# Necesita las herramientas de línea de órdenes de Xcode y cmake (macos/preparar.sh lo instala en .venv).
set -euo pipefail

VERSION=1.25.2
HUELLA=1dbaac44e7579d5bc8847ca8db4b2e8b9fd3961041f35ee20def4958301e1089
DIRECCION="https://openal-soft.org/openal-releases/openal-soft-$VERSION.tar.bz2"

aqui="$(cd "$(dirname "$0")" && pwd)"
salida="${1:-$aqui/bibliotecas/libopenal.dylib}"
cmake="${CMAKE:-$aqui/../.venv/bin/cmake}"
[ -x "$cmake" ] || cmake="$(command -v cmake || true)"
if [ -z "$cmake" ]; then
    echo "Falta cmake. Ejecuta antes macos/preparar.sh." >&2
    exit 1
fi

trabajo="$(mktemp -d)"
trap 'rm -rf "$trabajo"' EXIT
curl --fail --silent --show-error --location --output "$trabajo/openal.tar.bz2" "$DIRECCION"
echo "$HUELLA  $trabajo/openal.tar.bz2" | shasum -a 256 --check --quiet
mkdir "$trabajo/codigo"
tar xjf "$trabajo/openal.tar.bz2" -C "$trabajo/codigo" --strip-components 1

# HAVE_WFUNCTION_EFFECTS=OFF quita un aviso del compilador que el proyecto trata como error: con el clang 21 de Apple salta en
# alc/backends/coreaudio.cpp y no deja compilar. Es solo un aviso: el código que sale es el mismo.
"$cmake" -S "$trabajo/codigo" -B "$trabajo/obra" -DHAVE_WFUNCTION_EFFECTS=OFF \
    -DCMAKE_BUILD_TYPE=Release -DCMAKE_OSX_ARCHITECTURES="arm64;x86_64" -DCMAKE_OSX_DEPLOYMENT_TARGET=11.0 \
    -DALSOFT_UTILS=OFF -DALSOFT_EXAMPLES=OFF -DALSOFT_TESTS=OFF -DALSOFT_INSTALL=OFF \
    -DALSOFT_REQUIRE_COREAUDIO=ON -DALSOFT_BACKEND_PORTAUDIO=OFF -DALSOFT_BACKEND_SDL2=OFF -DALSOFT_BACKEND_SDL3=OFF \
    > "$trabajo/preparar.txt" 2>&1 || { tail -30 "$trabajo/preparar.txt" >&2; exit 1; }
"$cmake" --build "$trabajo/obra" --parallel "${HILOS:-4}" > "$trabajo/compilar.txt" 2>&1 || { tail -30 "$trabajo/compilar.txt" >&2; exit 1; }

mkdir -p "$(dirname "$salida")"
cp -L "$trabajo/obra/libopenal.dylib" "$salida"
install_name_tool -id @rpath/libopenal.dylib "$salida"
strip -x "$salida"
codesign --force --sign - "$salida"
echo "OpenAL Soft $VERSION compilada en $salida: $(lipo -archs "$salida")"

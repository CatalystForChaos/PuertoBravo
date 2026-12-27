#!/bin/bash
# Abre Puerto Bravo en el Mac: con dos clics en el Finder o desde Terminal. La primera vez, antes, macos/preparar.sh.
cd "$(dirname "$0")" || exit 1
if [ ! -x .venv/bin/python ]; then
    echo "Falta preparar el juego. Ejecuta: $PWD/macos/preparar.sh"
    exit 1
fi
exec .venv/bin/python -m macos "$@"

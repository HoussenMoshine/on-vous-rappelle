#!/usr/bin/env bash
# Lance ON VOUS RAPPELLE depuis n'importe quel dossier.
cd "$(dirname "$0")" || exit 1
exec python3 main.py "$@"

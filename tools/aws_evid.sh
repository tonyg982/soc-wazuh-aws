#!/usr/bin/env bash
# Uso: aws_evid.sh carpeta nombre "título" 'comando aws ...'  -> ejecuta, guarda log y genera captura PNG
R="$(cd "$(dirname "$0")/.." && pwd)"; mkdir -p "$R/img/$1" "$R/logs"
{ echo "\$ $4"; eval "$4" 2>&1; } | sed -E 's/[0-9]{12}/<id-cuenta>/g' | tee "$R/logs/$1-$2.txt" | "$PY" "$R/tools/term.py" "$R/img/$1/$2.png" "$3" - >/dev/null

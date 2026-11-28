#!/usr/bin/env bash
# Uso: evid.sh IP carpeta nombre "título" "comando remoto"
# Ejecuta el comando por SSH, guarda la salida en logs/ y genera la captura PNG de terminal.
set -u
R="$(cd "$(dirname "$0")/.." && pwd)"; PY="${PY:-python3}"
IP=$1; OUT="$R/img/$2"; N=$3; T=$4; CMD=$5
mkdir -p "$OUT" "$R/logs"
{ echo "\$ ${LABEL:-$CMD}"; ssh -i ~/.ssh/soc-wazuh-kp.pem -o StrictHostKeyChecking=accept-new ec2-user@"$IP" "$CMD" 2>&1; } | tee "$R/logs/$2-$N.txt" | "$PY" "$R/tools/term.py" "$OUT/$N.png" "$T" -

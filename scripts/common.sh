#!/usr/bin/env bash
# Funciones comunes: carga de configuración, bitácora y estado (IDs creados).
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$DIR/config.env"
STATE="$DIR/state.env"; touch "$STATE"; source "$STATE"
mkdir -p "$DIR/../logs"
# Todo lo que se imprime (comandos y salidas) se guarda con fecha en logs/
LOG="$DIR/../logs/$(basename "$0" .sh)-$(date +%Y%m%d-%H%M%S).log"
exec > >(tee -a "$LOG") 2>&1
echo "### $(basename "$0")  $(date '+%F %T')  región=$AWS_DEFAULT_REGION"

# run: muestra el comando (queda en la bitácora) y lo ejecuta.
run() { echo "\$ $*" >&2; "$@"; }
# guardar CLAVE VALOR: registra el ID creado para poder usarlo y limpiarlo después.
guardar() { grep -v "^$1=" "$STATE" > "$STATE.tmp" || true; echo "$1=\"$2\"" >> "$STATE.tmp"; mv "$STATE.tmp" "$STATE"; export "$1=$2"; }
tag() { echo "ResourceType=$1,Tags=[{Key=Project,Value=$PROYECTO},{Key=Name,Value=$2}]"; }
if [ -z "${MI_IP:-}" ]; then MI_IP="$(curl -s https://checkip.amazonaws.com | tr -d '[:space:]')"; fi
MI_CIDR="$MI_IP/32"
aws sts get-caller-identity --query Arn --output text >/dev/null 2>&1 || { echo "ERROR: credenciales de AWS inválidas o vencidas (reinicia el Learner Lab)."; exit 1; }

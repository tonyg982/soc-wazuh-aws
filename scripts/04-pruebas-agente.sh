#!/usr/bin/env bash
# FASE 3 (pruebas): genera alertas reales en EC2-02. 1) FIM: cambios en el sitio web. 2) Fuerza bruta SSH.
source "$(dirname "$0")/common.sh"
IP2=$(aws ec2 describe-instances --instance-ids "$I2" --query 'Reservations[0].Instances[0].PublicIpAddress' --output text)
S="ssh -i $KEY_FILE -o StrictHostKeyChecking=accept-new"
echo "== Prueba 1: integridad de archivos (alguien modifica el sitio y sube una web shell falsa)"
run $S ec2-user@"$IP2" "sudo sh -c 'echo \"<h1>SITIO DEFACEADO</h1>\" > /var/www/html/index.html; echo \"<?php system(\\\$_GET[c]); ?>\" > /var/www/html/shell.php; rm -f /var/www/html/shell.php'"
echo "== Prueba 2: fuerza bruta SSH (usuarios inexistentes, 12 intentos desde mi equipo)"
for u in admin root oracle test ubuntu postgres ftpuser guest git deploy backup user; do
  ssh -o BatchMode=yes -o PasswordAuthentication=no -o PreferredAuthentications=password -o ConnectTimeout=8 -o StrictHostKeyChecking=accept-new "$u@$IP2" true 2>&1 | tail -1 || true
done
echo "== Listo: espera ~1 minuto y revisa Security events en el dashboard."

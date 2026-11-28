#!/usr/bin/env bash
# FASE 3: instala Apache (sitio a vigilar) y el agente de Wazuh en EC2-02, lo registra con EC2-01
# y activa la integridad de archivos (FIM) en tiempo real sobre /var/www/html.
source "$(dirname "$0")/common.sh"
: "${I1:?}" "${I2:?}"
ip() { aws ec2 describe-instances --instance-ids "$1" --query "Reservations[0].Instances[0].$2" --output text; }
IP1=$(ip "$I1" PublicIpAddress); IP2=$(ip "$I2" PublicIpAddress); PRIV1=$(ip "$I1" PrivateIpAddress)
S="ssh -i $KEY_FILE -o StrictHostKeyChecking=accept-new"
VER=$($S ec2-user@"$IP1" "sudo /var/ossec/bin/wazuh-control info | grep -o '4\.[0-9.]*' | head -1")
echo "Versión del manager: $VER   IP privada del manager: $PRIV1"
run $S ec2-user@"$IP2" "sudo bash -s" <<REMOTE
set -e
dnf -y -q install httpd
echo '<h1>Sitio institucional (demo SOC)</h1>' > /var/www/html/index.html
systemctl enable --now httpd
rpm --import https://packages.wazuh.com/key/GPG-KEY-WAZUH
cat > /etc/yum.repos.d/wazuh.repo <<'EOF2'
[wazuh]
gpgcheck=1
gpgkey=https://packages.wazuh.com/key/GPG-KEY-WAZUH
enabled=1
name=EL-\$releasever - Wazuh
baseurl=https://packages.wazuh.com/4.x/yum/
protect=1
EOF2
WAZUH_MANAGER="$PRIV1" WAZUH_AGENT_NAME="ec2-02-agente" dnf -y -q install wazuh-agent-$VER
# FIM en tiempo real sobre el sitio web (dentro de <syscheck>)
sed -i 's#</syscheck>#  <directories realtime="yes" check_all="yes" report_changes="yes">/var/www/html</directories>\n  </syscheck>#' /var/ossec/etc/ossec.conf
systemctl daemon-reload; systemctl enable --now wazuh-agent
REMOTE
echo "== Listo: agente instalado. Verifica en el dashboard (Agents)."

#!/usr/bin/env bash
# FASE 4 (parte 3): activa el módulo AWS de Wazuh en EC2-01 para leer el bucket con el rol de la instancia.
source "$(dirname "$0")/common.sh"
: "${BUCKET:?ejecuta 05-cloudtrail.sh}"
IP1=$(aws ec2 describe-instances --instance-ids "$I1" --query 'Reservations[0].Instances[0].PublicIpAddress' --output text)
run ssh -i "$KEY_FILE" -o StrictHostKeyChecking=accept-new ec2-user@"$IP1" "sudo bash -s" <<REMOTE
set -e
cp -n /var/ossec/etc/ossec.conf /var/ossec/etc/ossec.conf.bak
grep -q 'aws-s3' /var/ossec/etc/ossec.conf || sed -i 's#</ossec_config>#  <wodle name="aws-s3">\n    <disabled>no</disabled>\n    <interval>2m</interval>\n    <run_on_start>yes</run_on_start>\n    <skip_on_error>yes</skip_on_error>\n    <bucket type="cloudtrail">\n      <name>$BUCKET</name>\n    </bucket>\n  </wodle>\n</ossec_config>#' /var/ossec/etc/ossec.conf
sed -i 's#<logall>no</logall>#<logall>no</logall>#' /var/ossec/etc/ossec.conf
# nivel de depuración del módulo para ver su actividad en ossec.log
grep -q 'wazuh_modules.debug' /var/ossec/etc/local_internal_options.conf || echo 'wazuh_modules.debug=1' >> /var/ossec/etc/local_internal_options.conf
systemctl restart wazuh-manager
REMOTE

#!/usr/bin/env bash
# FASE 1 (parte 2): par de llaves y dos EC2 (tipos pequeños para cuidar créditos).
# Costo aprox.: 2 x t3.micro (~$0.02/h) + EBS 60 GiB (~$0.16/día) + 2 IPv4 públicas (~$0.01/h).
source "$(dirname "$0")/common.sh"
: "${SUBNET:?ejecuta primero 01-red.sh}"
echo "== Par de llaves"
if [ ! -f "$KEY_FILE" ]; then
  run aws ec2 create-key-pair --key-name "$KEY_NAME" --key-type ed25519 --query KeyMaterial --output text > "$KEY_FILE"
  chmod 400 "$KEY_FILE"
fi
AMI=$(run aws ssm get-parameter --name /aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64 --query Parameter.Value --output text); guardar AMI "$AMI"
lanzar() { # nombre tipo disco sg
  run aws ec2 run-instances --image-id "$AMI" --instance-type "$2" --key-name "$KEY_NAME" --subnet-id "$SUBNET" \
    --security-group-ids "$4" --iam-instance-profile "Name=$PERFIL_IAM" --metadata-options HttpTokens=required,HttpEndpoint=enabled \
    --block-device-mappings "DeviceName=/dev/xvda,Ebs={VolumeSize=$3,VolumeType=gp3,DeleteOnTermination=true}" \
    --tag-specifications "$(tag instance "$1")" "$(tag volume "$1-disco")" --query 'Instances[0].InstanceId' --output text
}
echo "== EC2-01 (Wazuh) y EC2-02 (agente)"
I1=$(lanzar ec2-01-wazuh "$TIPO_WAZUH" "$DISCO_WAZUH_GB" "$SGW"); guardar I1 "$I1"
I2=$(lanzar ec2-02-agente "$TIPO_AGENTE" "$DISCO_AGENTE_GB" "$SGA"); guardar I2 "$I2"
run aws ec2 wait instance-running --instance-ids "$I1" "$I2"
run aws ec2 describe-instances --instance-ids "$I1" "$I2" --query 'Reservations[].Instances[].[Tags[?Key==`Name`]|[0].Value,InstanceId,InstanceType,PrivateIpAddress,PublicIpAddress,State.Name]' --output table
echo "== Prueba de conectividad por SSH (espera a que arranque el sistema)"
run aws ec2 wait instance-status-ok --instance-ids "$I1" "$I2"
for I in "$I1" "$I2"; do
  IP=$(aws ec2 describe-instances --instance-ids "$I" --query 'Reservations[0].Instances[0].PublicIpAddress' --output text)
  run ssh -i "$KEY_FILE" -o StrictHostKeyChecking=accept-new -o ConnectTimeout=15 ec2-user@"$IP" 'hostname; cat /etc/system-release; curl -sI -m 10 https://packages.wazuh.com | head -1'
done
echo "== Listo: fase 1 completa. Apaga las instancias al terminar con ./apagar.sh"

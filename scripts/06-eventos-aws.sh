#!/usr/bin/env bash
# FASE 4 (parte 2): genera eventos de administración permitidos (los registra CloudTrail).
source "$(dirname "$0")/common.sh"
echo "== Cambio administrativo riesgoso simulado: SG de prueba con SSH abierto a todo Internet, luego se revierte"
G=$(run aws ec2 create-security-group --group-name soc-demo-riesgo --description "demo SOC" --vpc-id "$VPC" --query GroupId --output text)
run aws ec2 authorize-security-group-ingress --group-id "$G" --protocol tcp --port 22 --cidr 0.0.0.0/0 >/dev/null
run aws ec2 revoke-security-group-ingress --group-id "$G" --protocol tcp --port 22 --cidr 0.0.0.0/0 >/dev/null
run aws ec2 delete-security-group --group-id "$G"
echo "== Otros eventos: consulta de identidad y cambio de etiqueta"
run aws sts get-caller-identity --query Arn --output text >/dev/null
run aws ec2 create-tags --resources "$I2" --tags Key=Revisado,Value=SOC

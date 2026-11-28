#!/usr/bin/env bash
# Elimina TODO lo creado por estos scripts (orden inverso). Pide confirmación.
source "$(dirname "$0")/common.sh"
read -r -p "Esto borra el proyecto completo en AWS. Escribe BORRAR para continuar: " R; [ "$R" = "BORRAR" ] || { echo cancelado; exit 0; }
[ -n "${I1:-}${I2:-}" ] && { run aws ec2 terminate-instances --instance-ids ${I1:-} ${I2:-} >/dev/null; run aws ec2 wait instance-terminated --instance-ids ${I1:-} ${I2:-}; }
run aws ec2 delete-key-pair --key-name "$KEY_NAME" || true; rm -f "$KEY_FILE"
[ -n "${SGW:-}" ] && run aws ec2 delete-security-group --group-id "$SGW"
[ -n "${SGA:-}" ] && run aws ec2 delete-security-group --group-id "$SGA"
[ -n "${RTASSOC:-}" ] && run aws ec2 disassociate-route-table --association-id "$RTASSOC"
[ -n "${RT:-}" ] && run aws ec2 delete-route-table --route-table-id "$RT"
[ -n "${IGW:-}" ] && { run aws ec2 detach-internet-gateway --internet-gateway-id "$IGW" --vpc-id "$VPC"; run aws ec2 delete-internet-gateway --internet-gateway-id "$IGW"; }
[ -n "${SUBNET:-}" ] && run aws ec2 delete-subnet --subnet-id "$SUBNET"
[ -n "${NACL:-}" ] && run aws ec2 delete-network-acl --network-acl-id "$NACL"
[ -n "${VPC:-}" ] && run aws ec2 delete-vpc --vpc-id "$VPC"
: > "$STATE"; echo "== Proyecto eliminado"

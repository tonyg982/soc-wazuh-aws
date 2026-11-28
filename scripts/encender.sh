#!/usr/bin/env bash
# Enciende las instancias y muestra sus nuevas IP públicas (cambian en cada arranque).
source "$(dirname "$0")/common.sh"
run aws ec2 start-instances --instance-ids ${I1:?} ${I2:?} >/dev/null
run aws ec2 wait instance-running --instance-ids "$I1" "$I2"
run aws ec2 describe-instances --instance-ids "$I1" "$I2" --query 'Reservations[].Instances[].[Tags[?Key==`Name`]|[0].Value,PrivateIpAddress,PublicIpAddress]' --output table

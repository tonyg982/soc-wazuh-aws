#!/usr/bin/env bash
# Solo lectura: lista lo que existe del proyecto y puede estar cobrando.
source "$(dirname "$0")/common.sh"
run aws ec2 describe-instances --filters "Name=tag:Project,Values=$PROYECTO" "Name=instance-state-name,Values=pending,running,stopping,stopped" --query 'Reservations[].Instances[].[Tags[?Key==`Name`]|[0].Value,InstanceType,State.Name,PublicIpAddress]' --output table
run aws ec2 describe-volumes --filters "Name=tag:Project,Values=$PROYECTO" --query 'Volumes[].[VolumeId,Size,State]' --output table
run aws ec2 describe-addresses --query 'Addresses[].[PublicIp,AssociationId]' --output table

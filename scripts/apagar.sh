#!/usr/bin/env bash
# Apaga las instancias (el cómputo deja de cobrar; el disco EBS sigue costando centavos).
source "$(dirname "$0")/common.sh"
run aws ec2 stop-instances --instance-ids ${I1:?} ${I2:?} --query 'StoppingInstances[].[InstanceId,CurrentState.Name]' --output text

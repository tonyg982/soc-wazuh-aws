#!/usr/bin/env bash
# FASE 1 (parte 1): VPC, subred pública, Internet Gateway, rutas, NACL y Security Groups.
# Costo: $0 (ningún recurso de red de esta fase se cobra).
source "$(dirname "$0")/common.sh"
echo "IP del administrador: $MI_CIDR"

echo "== VPC"
VPC=$(run aws ec2 create-vpc --cidr-block "$VPC_CIDR" --tag-specifications "$(tag vpc vpc-soc)" --query Vpc.VpcId --output text); guardar VPC "$VPC"
run aws ec2 modify-vpc-attribute --vpc-id "$VPC" --enable-dns-hostnames '{"Value":true}'

echo "== Subred pública"
AZ=$(run aws ec2 describe-availability-zones --query 'AvailabilityZones[0].ZoneName' --output text)
SUBNET=$(run aws ec2 create-subnet --vpc-id "$VPC" --cidr-block "$SUBNET_CIDR" --availability-zone "$AZ" --tag-specifications "$(tag subnet subnet-publica)" --query Subnet.SubnetId --output text); guardar SUBNET "$SUBNET"
run aws ec2 modify-subnet-attribute --subnet-id "$SUBNET" --map-public-ip-on-launch

echo "== Internet Gateway y tabla de rutas"
IGW=$(run aws ec2 create-internet-gateway --tag-specifications "$(tag internet-gateway igw-soc)" --query InternetGateway.InternetGatewayId --output text); guardar IGW "$IGW"
run aws ec2 attach-internet-gateway --internet-gateway-id "$IGW" --vpc-id "$VPC"
RT=$(run aws ec2 create-route-table --vpc-id "$VPC" --tag-specifications "$(tag route-table rt-publica)" --query RouteTable.RouteTableId --output text); guardar RT "$RT"
run aws ec2 create-route --route-table-id "$RT" --destination-cidr-block 0.0.0.0/0 --gateway-id "$IGW" >/dev/null
RTASSOC=$(run aws ec2 associate-route-table --route-table-id "$RT" --subnet-id "$SUBNET" --query AssociationId --output text); guardar RTASSOC "$RTASSOC"

echo "== NACL (sin estado: hay que permitir ida y vuelta)"
NACL=$(run aws ec2 create-network-acl --vpc-id "$VPC" --tag-specifications "$(tag network-acl nacl-soc)" --query NetworkAcl.NetworkAclId --output text); guardar NACL "$NACL"
ent() { run aws ec2 create-network-acl-entry --network-acl-id "$NACL" --ingress --rule-number "$1" --protocol "$2" --port-range "From=$3,To=$3" --cidr-block "$4" --rule-action allow; }
ents() { run aws ec2 create-network-acl-entry --network-acl-id "$NACL" --egress  --rule-number "$1" --protocol "$2" --port-range "From=$3,To=$4" --cidr-block "$5" --rule-action allow; }
# Entrada
ent 100 6 22  "$MI_CIDR"                    # SSH solo desde el administrador
ent 110 6 443 "$MI_CIDR"                    # Dashboard de Wazuh por HTTPS
ent 120 6 80  "$MI_CIDR"                    # Sitio web Apache (EC2-02)
run aws ec2 create-network-acl-entry --network-acl-id "$NACL" --ingress --rule-number 130 --protocol 6 --port-range From=1514,To=1515 --cidr-block "$SUBNET_CIDR" --rule-action allow  # agente -> Wazuh
run aws ec2 create-network-acl-entry --network-acl-id "$NACL" --ingress --rule-number 140 --protocol 6  --port-range From=1024,To=65535 --cidr-block 0.0.0.0/0 --rule-action allow  # respuestas TCP
run aws ec2 create-network-acl-entry --network-acl-id "$NACL" --ingress --rule-number 150 --protocol 17 --port-range From=1024,To=65535 --cidr-block 0.0.0.0/0 --rule-action allow  # respuestas UDP (DNS/NTP)
# Salida
ents 100 6  80   80   0.0.0.0/0              # actualizaciones
ents 110 6  443  443  0.0.0.0/0              # paquetes, AWS APIs
ents 120 6  1514 1515 "$SUBNET_CIDR"         # agente -> Wazuh
ents 130 6  1024 65535 0.0.0.0/0              # respuestas al administrador
ents 140 17 53   53   0.0.0.0/0              # DNS
ents 150 17 123  123  0.0.0.0/0              # NTP
OLD=$(run aws ec2 describe-network-acls --filters "Name=association.subnet-id,Values=$SUBNET" --query 'NetworkAcls[0].Associations[0].NetworkAclAssociationId' --output text)
run aws ec2 replace-network-acl-association --association-id "$OLD" --network-acl-id "$NACL" >/dev/null

echo "== Security Groups (con estado)"
SGA=$(run aws ec2 create-security-group --group-name soc-agente --description "EC2-02 monitoreada" --vpc-id "$VPC" --tag-specifications "$(tag security-group sg-agente)" --query GroupId --output text); guardar SGA "$SGA"
SGW=$(run aws ec2 create-security-group --group-name soc-wazuh --description "EC2-01 Wazuh SIEM" --vpc-id "$VPC" --tag-specifications "$(tag security-group sg-wazuh)" --query GroupId --output text); guardar SGW "$SGW"
for p in 22 443; do run aws ec2 authorize-security-group-ingress --group-id "$SGW" --protocol tcp --port "$p" --cidr "$MI_CIDR" >/dev/null; done
for p in 1514 1515; do run aws ec2 authorize-security-group-ingress --group-id "$SGW" --protocol tcp --port "$p" --source-group "$SGA" >/dev/null; done
for p in 22 80; do run aws ec2 authorize-security-group-ingress --group-id "$SGA" --protocol tcp --port "$p" --cidr "$MI_CIDR" >/dev/null; done
echo "== Listo: red de la fase 1 creada. IDs en state.env"

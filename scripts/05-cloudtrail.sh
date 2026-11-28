#!/usr/bin/env bash
# FASE 4 (parte 1): bucket S3 privado + trail de CloudTrail con eventos de administración.
source "$(dirname "$0")/common.sh"
ACC=$(aws sts get-caller-identity --query Account --output text)
BUCKET="soc-wazuh-trail-$(echo "$ACC" | sha256sum | cut -c1-8)-$RANDOM"; guardar BUCKET "$BUCKET"
echo "== Bucket S3 privado"
run aws s3api create-bucket --bucket "$BUCKET" --region us-east-1 >/dev/null
run aws s3api put-public-access-block --bucket "$BUCKET" --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
run aws s3api put-bucket-encryption --bucket "$BUCKET" --server-side-encryption-configuration '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}'
echo "== Política del bucket: solo CloudTrail puede escribir"
cat > "$DIR/../logs/bucket-policy.json" <<POL
{"Version":"2012-10-17","Statement":[
 {"Sid":"CloudTrailAclCheck","Effect":"Allow","Principal":{"Service":"cloudtrail.amazonaws.com"},"Action":"s3:GetBucketAcl","Resource":"arn:aws:s3:::$BUCKET"},
 {"Sid":"CloudTrailWrite","Effect":"Allow","Principal":{"Service":"cloudtrail.amazonaws.com"},"Action":"s3:PutObject","Resource":"arn:aws:s3:::$BUCKET/AWSLogs/$ACC/*","Condition":{"StringEquals":{"s3:x-amz-acl":"bucket-owner-full-control"}}}]}
POL
run aws s3api put-bucket-policy --bucket "$BUCKET" --policy "file://$DIR/../logs/bucket-policy.json"
echo "== Trail de CloudTrail (eventos de administración, todas las regiones)"
run aws cloudtrail create-trail --name trail-soc --s3-bucket-name "$BUCKET" --is-multi-region-trail --enable-log-file-validation --query '[Name,S3BucketName,IsMultiRegionTrail]' --output text
run aws cloudtrail put-event-selectors --trail-name trail-soc --event-selectors '[{"ReadWriteType":"All","IncludeManagementEvents":true}]' >/dev/null
run aws cloudtrail start-logging --name trail-soc
run aws cloudtrail get-trail-status --name trail-soc --query '[IsLogging,LatestDeliveryError]' --output text
echo "== Listo. Los logs llegan a S3 en ~5 minutos."

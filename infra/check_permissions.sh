#!/usr/bin/env bash
# Kiểm tra role BTC cấp (hackathon-bedrock-lambda) làm được gì, để chốt kiến trúc lưu trữ.
# Chạy trong AWS CloudShell (us-east-1):  bash check_permissions.sh
# Script tự dọn sạch mọi tài nguyên tạo ra. Chi phí gần như 0.
#
# Ý tưởng: role không có quyền DynamoDB/S3 trong identity policy, nhưng trong CÙNG tài khoản,
# resource-based policy (table policy / bucket policy) cấp quyền cho role là đủ —
# nếu không bị SCP hoặc permissions boundary chặn. Script thử đúng điều đó.

set -u
export AWS_PAGER=""
REGION=us-east-1
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
ROLE_ARN="arn:aws:iam::${ACCOUNT}:role/hackathon-bedrock-lambda"
SUFFIX=$RANDOM
TABLE="permtest-${SUFFIX}"
BUCKET="permtest-${ACCOUNT}-${SUFFIX}"
FN="permtest-${SUFFIX}"
WORK=$(mktemp -d)

say() { printf '\n=== %s ===\n' "$*"; }

cleanup() {
  say "Dọn dẹp"
  aws lambda delete-function --function-name "$FN" --region $REGION 2>/dev/null && echo "đã xóa Lambda"
  aws dynamodb delete-table --table-name "$TABLE" --region $REGION >/dev/null 2>&1 && echo "đã xóa bảng"
  aws s3 rb "s3://$BUCKET" --force >/dev/null 2>&1 && echo "đã xóa bucket"
  rm -rf "$WORK"
}
trap cleanup EXIT

say "Role"
aws iam get-role --role-name hackathon-bedrock-lambda --query 'Role.[Arn,PermissionsBoundary.PermissionsBoundaryArn]' --output text 2>&1 | head -3

say "Tạo bảng DynamoDB + table policy cho role"
aws dynamodb create-table --table-name "$TABLE" --region $REGION \
  --attribute-definitions AttributeName=pk,AttributeType=S \
  --key-schema AttributeName=pk,KeyType=HASH --billing-mode PAY_PER_REQUEST >/dev/null \
  && aws dynamodb wait table-exists --table-name "$TABLE" --region $REGION && echo "tạo bảng: OK"
TABLE_ARN="arn:aws:dynamodb:${REGION}:${ACCOUNT}:table/${TABLE}"
aws dynamodb put-resource-policy --region $REGION --resource-arn "$TABLE_ARN" --policy "{
  \"Version\":\"2012-10-17\",
  \"Statement\":[{\"Effect\":\"Allow\",\"Principal\":{\"AWS\":\"$ROLE_ARN\"},
  \"Action\":[\"dynamodb:GetItem\",\"dynamodb:PutItem\",\"dynamodb:UpdateItem\",\"dynamodb:DeleteItem\",\"dynamodb:Query\"],
  \"Resource\":\"$TABLE_ARN\"}]}" >/dev/null && echo "table policy: OK"

say "Tạo bucket S3 + bucket policy cho role"
aws s3api create-bucket --bucket "$BUCKET" --region $REGION >/dev/null && echo "tạo bucket: OK"
aws s3api put-bucket-policy --bucket "$BUCKET" --policy "{
  \"Version\":\"2012-10-17\",
  \"Statement\":[{\"Effect\":\"Allow\",\"Principal\":{\"AWS\":\"$ROLE_ARN\"},
  \"Action\":[\"s3:GetObject\",\"s3:PutObject\"],\"Resource\":\"arn:aws:s3:::$BUCKET/*\"}]}" && echo "bucket policy: OK"

say "Tạo Lambda thử nghiệm với role BTC"
cat > "$WORK/t.py" <<'PY'
import os, boto3

def _try(fn):
    try:
        fn(); return "OK"
    except Exception as e:
        return f"LỖI: {type(e).__name__}: {str(e)[:160]}"

def _nova(model):
    rt = boto3.client("bedrock-runtime")
    return lambda: rt.converse(modelId=model,
        messages=[{"role": "user", "content": [{"text": "Chào"}]}],
        inferenceConfig={"maxTokens": 10})

def handler(event, context):
    ddb = boto3.client("dynamodb"); s3 = boto3.client("s3")
    t, b = os.environ["TABLE"], os.environ["BUCKET"]
    return {
        "dynamodb_put": _try(lambda: ddb.put_item(TableName=t, Item={"pk": {"S": "x"}})),
        "dynamodb_get": _try(lambda: ddb.get_item(TableName=t, Key={"pk": {"S": "x"}})),
        "s3_put": _try(lambda: s3.put_object(Bucket=b, Key="x.txt", Body=b"x")),
        "s3_presign_get": _try(lambda: s3.generate_presigned_url("get_object", Params={"Bucket": b, "Key": "x.txt"})),
        "nova_lite": _try(_nova("us.amazon.nova-lite-v1:0")),
        "nova_2_lite": _try(_nova("us.amazon.nova-2-lite-v1:0")),
        "nova_micro": _try(_nova("us.amazon.nova-micro-v1:0")),
        "deepseek_v3_2": _try(_nova("deepseek.v3.2")),
    }
PY
(cd "$WORK" && python3 -c "import zipfile; z=zipfile.ZipFile('f.zip','w'); z.write('t.py'); z.close()")
aws lambda create-function --function-name "$FN" --region $REGION --runtime python3.12 \
  --role "$ROLE_ARN" --handler t.handler --timeout 60 --zip-file "fileb://$WORK/f.zip" \
  --environment "Variables={TABLE=$TABLE,BUCKET=$BUCKET}" >/dev/null \
  && aws lambda wait function-active-v2 --function-name "$FN" --region $REGION && echo "tạo Lambda: OK"

say "Kết quả từ BÊN TRONG Lambda (quan trọng nhất)"
sleep 10  # chờ policy có hiệu lực
aws lambda invoke --function-name "$FN" --region $REGION "$WORK/out.json" >/dev/null && \
  python3 -c "import json;[print(f'{k:16} {v}') for k,v in json.load(open('$WORK/out.json')).items()]"

say "Lambda Function URL công khai (cho webhook SePay / API)"
aws lambda create-function-url-config --function-name "$FN" --region $REGION --auth-type NONE \
  --query FunctionUrl --output text 2>&1 | tail -1
aws lambda add-permission --function-name "$FN" --region $REGION --statement-id url \
  --action lambda:InvokeFunctionUrl --principal "*" --function-url-auth-type NONE >/dev/null 2>&1 \
  && echo "quyền public InvokeFunctionUrl: OK" || echo "quyền public InvokeFunctionUrl: LỖI"

say "Dịch vụ cho frontend"
aws s3api get-public-access-block --bucket "$BUCKET" --query 'PublicAccessBlockConfiguration' --output text 2>&1 | head -1
aws cloudfront list-distributions --max-items 1 >/dev/null 2>&1 && echo "CloudFront: OK" || echo "CloudFront: LỖI"
aws amplify list-apps --region $REGION >/dev/null 2>&1 && echo "Amplify (list): OK" || echo "Amplify: LỖI"

say "Công cụ có sẵn"
for c in python3 node npm git uv agentcore sam cdk; do printf '%-10s %s\n' $c "$(command -v $c || echo 'không có')"; done

echo
echo "Xong. Hãy copy TOÀN BỘ kết quả gửi lại."

#!/usr/bin/env bash
# Deploy backend lên AWS. Chạy trong CloudShell (us-east-1), từ thư mục gốc repo:
#   bash infra/deploy.sh
# Chạy lại bao nhiêu lần cũng được (idempotent): lần đầu tạo tài nguyên, các lần sau cập nhật code.
#
# Secret KHÔNG nằm trong repo: lưu ở ~/.phongtro.env trong CloudShell (tự tạo lần đầu).
#   AUTH_SECRET      tự sinh
#   SEPAY_API_KEY    điền tay khi đã đăng ký SePay
#   PUBLIC_WEB_URL   điền URL frontend (Vercel) khi có
# ⚠️ Sau 23:59:59 ngày 03/12/2026 KHÔNG chạy lại script này (luật cuộc thi).

set -euo pipefail
export AWS_PAGER=""
REGION=us-east-1
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
ROLE_ARN="arn:aws:iam::${ACCOUNT}:role/hackathon-bedrock-lambda"
AC_ROLE_ARN="arn:aws:iam::${ACCOUNT}:role/hackathon-bedrock-agentcore"   # agent trên AgentCore dùng chung bảng + bucket
TABLE=phongtro-data
BUCKET="phongtro-anh-${ACCOUNT}"
FN=phongtro-api
ENV_FILE="$HOME/.phongtro.env"
ROOT=$(cd "$(dirname "$0")/.." && pwd)

say() { printf '\n=== %s ===\n' "$*"; }

# ---------- secret ----------
if [ ! -f "$ENV_FILE" ]; then
  say "Tạo $ENV_FILE"
  cat > "$ENV_FILE" <<EOF
AUTH_SECRET=$(python3 -c 'import secrets;print(secrets.token_urlsafe(32))')
SEPAY_API_KEY=
PUBLIC_WEB_URL=http://localhost:3000
MODEL_CHAT=us.amazon.nova-pro-v1:0
MODEL_VISION=deepseek:flash
MODEL_VISION_2=deepseek:flash-think
MODEL_DINH_VI=deepseek:flash
DEEPSEEK_API_KEY=
BUDGET_USD=10
EOF
  chmod 600 "$ENV_FILE"
fi
# shellcheck disable=SC1090
source "$ENV_FILE"
if [[ "${PUBLIC_WEB_URL:-}" == *localhost* ]]; then
  echo "⚠️  PUBLIC_WEB_URL trong $ENV_FILE vẫn là $PUBLIC_WEB_URL → link hóa đơn AI gửi người thuê sẽ không mở được."
  echo "   Sửa: sed -i 's|^PUBLIC_WEB_URL=.*|PUBLIC_WEB_URL=https://<tên-miền-vercel>|' $ENV_FILE  rồi chạy lại."
fi

# ---------- DynamoDB ----------
say "DynamoDB: $TABLE"
if ! aws dynamodb describe-table --table-name "$TABLE" --region $REGION >/dev/null 2>&1; then
  aws dynamodb create-table --table-name "$TABLE" --region $REGION \
    --attribute-definitions AttributeName=pk,AttributeType=S AttributeName=sk,AttributeType=S \
    --key-schema AttributeName=pk,KeyType=HASH AttributeName=sk,KeyType=RANGE \
    --billing-mode PAY_PER_REQUEST >/dev/null
  aws dynamodb wait table-exists --table-name "$TABLE" --region $REGION
  echo "đã tạo bảng"
fi
TABLE_ARN="arn:aws:dynamodb:${REGION}:${ACCOUNT}:table/${TABLE}"
aws dynamodb put-resource-policy --region $REGION --resource-arn "$TABLE_ARN" --policy "{
  \"Version\":\"2012-10-17\",
  \"Statement\":[{\"Sid\":\"AppRoles\",\"Effect\":\"Allow\",\"Principal\":{\"AWS\":[\"$ROLE_ARN\",\"$AC_ROLE_ARN\"]},
  \"Action\":[\"dynamodb:GetItem\",\"dynamodb:PutItem\",\"dynamodb:UpdateItem\",\"dynamodb:DeleteItem\",\"dynamodb:Query\"],
  \"Resource\":\"$TABLE_ARN\"}]}" >/dev/null
echo "table policy: OK"

# ---------- S3 ----------
say "S3: $BUCKET"
if ! aws s3api head-bucket --bucket "$BUCKET" 2>/dev/null; then
  aws s3api create-bucket --bucket "$BUCKET" --region $REGION >/dev/null
  echo "đã tạo bucket"
fi
aws s3api put-bucket-policy --bucket "$BUCKET" --policy "{
  \"Version\":\"2012-10-17\",
  \"Statement\":[{\"Sid\":\"AppRoles\",\"Effect\":\"Allow\",\"Principal\":{\"AWS\":[\"$ROLE_ARN\",\"$AC_ROLE_ARN\"]},
  \"Action\":[\"s3:GetObject\",\"s3:PutObject\"],\"Resource\":\"arn:aws:s3:::$BUCKET/*\"}]}"
# Trình duyệt tải ảnh lên thẳng S3 qua presigned URL → cần CORS
aws s3api put-bucket-cors --bucket "$BUCKET" --cors-configuration '{
  "CORSRules":[{"AllowedOrigins":["*"],"AllowedMethods":["PUT","GET"],"AllowedHeaders":["*"],"MaxAgeSeconds":3000}]}'
echo "bucket policy + CORS: OK"

# ---------- đóng gói ----------
say "Đóng gói code"
BUILD=$(mktemp -d)
cp -r "$ROOT/backend/app" "$ROOT/backend/billing" "$BUILD/"
find "$BUILD" -name '__pycache__' -prune -exec rm -rf {} +
VENDOR=""
if [ -n "${AGENT_RUNTIME_ARN:-}" ]; then
  # boto3 sẵn trong Lambda có thể quá cũ, chưa có client "bedrock-agentcore" → đóng gói bản mới
  pip3 install --quiet --target "$BUILD" boto3 >/dev/null
  VENDOR="boto3 botocore s3transfer jmespath dateutil urllib3 six.py"
  echo "đã kèm boto3 mới (để gọi AgentCore)"
fi
# Pillow (cắt/xoay ảnh đồng hồ) — bản build cho Lambda Linux x86_64, Python 3.12
pip3 install --quiet --target "$BUILD" --platform manylinux2014_x86_64 --only-binary=:all: \
  --python-version 3.12 --implementation cp pillow >/dev/null
VENDOR="$VENDOR PIL pillow.libs"
echo "đã kèm Pillow"
(cd "$BUILD" && VENDOR="$VENDOR" python3 - <<'PY'
import os, zipfile
with zipfile.ZipFile("lambda.zip", "w", zipfile.ZIP_DEFLATED) as z:
    vendor = os.environ.get("VENDOR", "").split()
    for d in ["app", "billing"] + vendor:
        if os.path.isfile(d):
            z.write(d)
            continue
        if not os.path.isdir(d):
            continue
        for root, _, fs in os.walk(d):
            if "__pycache__" in root:
                continue
            for f in fs:
                # code của mình: chỉ .py; thư viện vendor (botocore cần cả data/*.json): lấy hết
                if d in vendor or f.endswith(".py"):
                    z.write(os.path.join(root, f))
PY
)
echo "zip: $(du -h "$BUILD/lambda.zip" | cut -f1)"

ENV_JSON=$(python3 - <<PY
import json
print(json.dumps({"Variables": {
  "TABLE_NAME": "$TABLE", "BUCKET_NAME": "$BUCKET",
  "AUTH_SECRET": "$AUTH_SECRET", "SEPAY_API_KEY": "${SEPAY_API_KEY:-}",
  "PUBLIC_WEB_URL": "$PUBLIC_WEB_URL", "MODEL_CHAT": "$MODEL_CHAT", "MODEL_VISION": "$MODEL_VISION",
  "MODEL_VISION_2": "${MODEL_VISION_2-deepseek:flash-think}",
  "MODEL_DINH_VI": "${MODEL_DINH_VI-deepseek:flash}",
  "DEEPSEEK_API_KEY": "${DEEPSEEK_API_KEY:-}",
  "AGENT_RUNTIME_ARN": "${AGENT_RUNTIME_ARN:-}",
  "BUDGET_USD": "$BUDGET_USD",
}}))
PY
)

# ---------- Lambda ----------
say "Lambda: $FN"
if aws lambda get-function --function-name "$FN" --region $REGION >/dev/null 2>&1; then
  aws lambda update-function-code --function-name "$FN" --region $REGION \
    --zip-file "fileb://$BUILD/lambda.zip" >/dev/null
  aws lambda wait function-updated-v2 --function-name "$FN" --region $REGION
  aws lambda update-function-configuration --function-name "$FN" --region $REGION \
    --environment "$ENV_JSON" --timeout 120 --memory-size 512 >/dev/null
  aws lambda wait function-updated-v2 --function-name "$FN" --region $REGION
  echo "đã cập nhật code + cấu hình"
else
  aws logs create-log-group --log-group-name "/aws/lambda/$FN" --region $REGION 2>/dev/null || true
  aws logs put-retention-policy --log-group-name "/aws/lambda/$FN" --retention-in-days 7 --region $REGION || true
  aws lambda create-function --function-name "$FN" --region $REGION --runtime python3.12 \
    --role "$ROLE_ARN" --handler app.handler.lambda_handler --timeout 120 --memory-size 512 \
    --zip-file "fileb://$BUILD/lambda.zip" --environment "$ENV_JSON" >/dev/null
  aws lambda wait function-active-v2 --function-name "$FN" --region $REGION
  echo "đã tạo Lambda"
fi

# ---------- Function URL ----------
say "Function URL"
CORS='{"AllowOrigins":["*"],"AllowMethods":["*"],"AllowHeaders":["content-type","authorization"],"MaxAge":3600}'
if ! URL=$(aws lambda get-function-url-config --function-name "$FN" --region $REGION --query FunctionUrl --output text 2>/dev/null); then
  URL=$(aws lambda create-function-url-config --function-name "$FN" --region $REGION --auth-type NONE \
    --cors "$CORS" --query FunctionUrl --output text)
  aws lambda add-permission --function-name "$FN" --region $REGION --statement-id public-url \
    --action lambda:InvokeFunctionUrl --principal "*" --function-url-auth-type NONE >/dev/null
  # Từ 10/2025 URL công khai cần thêm quyền InvokeFunction (giới hạn qua Function URL)
  aws lambda add-permission --function-name "$FN" --region $REGION --statement-id public-url-invoke \
    --action lambda:InvokeFunction --principal "*" --invoked-via-function-url >/dev/null 2>&1 || true
else
  aws lambda update-function-url-config --function-name "$FN" --region $REGION --cors "$CORS" >/dev/null
fi
URL=${URL%/}
echo "$URL"

# ---------- kiểm tra ----------
say "Kiểm tra"
sleep 3
CODE=$(curl -s -o /tmp/pt.json -w '%{http_code}' "$URL/api/public/hoa-don?t=khong-co")
echo "GET /api/public/hoa-don → HTTP $CODE $(cat /tmp/pt.json)"
[ "$CODE" = "404" ] && echo "✅ API chạy" || echo "⚠️  API chưa chạy đúng — gửi kết quả này cho Claude"

rm -rf "$BUILD"
echo
echo "API URL: $URL"
echo "→ Dùng URL này cho NEXT_PUBLIC_API_URL ở frontend và cho webhook SePay ($URL/webhooks/sepay)."

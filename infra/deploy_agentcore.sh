#!/usr/bin/env bash
# Deploy agent lên Amazon Bedrock AgentCore Runtime, rồi cho Lambda quyền gọi agent.
# Chạy trong CloudShell (us-east-1), từ thư mục gốc repo, SAU KHI đã chạy infra/deploy.sh ít nhất 1 lần:
#   bash infra/deploy_agentcore.sh
#
# Theo FAQ BTC: dùng bedrock-agentcore-starter-toolkit, role hackathon-bedrock-agentcore,
# kiểu deploy direct_code_deploy (kiểu container qua CodeBuild không dùng được).
# Role đó chỉ gọi được Nova → quyền DynamoDB/S3 cấp qua table/bucket policy (deploy.sh đã làm).
# ⚠️ Sau 23:59:59 ngày 03/12/2026 KHÔNG chạy lại script này.

set -euo pipefail
export AWS_PAGER=""
export AGENTCORE_SUPPRESS_RECOMMENDATION=1
REGION=us-east-1
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
AC_ROLE="arn:aws:iam::${ACCOUNT}:role/hackathon-bedrock-agentcore"
LAMBDA_ROLE="arn:aws:iam::${ACCOUNT}:role/hackathon-bedrock-lambda"
NAME=phongtro_agent
ENV_FILE="$HOME/.phongtro.env"
ROOT=$(cd "$(dirname "$0")/.." && pwd)
BUILD="$HOME/phongtro-agentcore-build"

say() { printf '\n=== %s ===\n' "$*"; }

[ -f "$ENV_FILE" ] || { echo "Chưa có $ENV_FILE — chạy bash infra/deploy.sh trước"; exit 1; }

say "Công cụ"
export PATH="$HOME/.local/bin:$PATH"
# Python của CloudShell chạy trong virtualenv → không dùng --user
command -v uv >/dev/null || pip3 install --quiet uv || pip3 install --user --quiet uv
command -v agentcore >/dev/null || uv tool install --quiet bedrock-agentcore-starter-toolkit
agentcore --help >/dev/null 2>&1 && echo "agentcore: OK" || { echo "Không chạy được lệnh agentcore"; exit 1; }

say "Chuẩn bị code"
rm -rf "$BUILD" && mkdir -p "$BUILD"
cp -r "$ROOT/backend/app" "$ROOT/backend/billing" "$ROOT/backend/agentcore_app.py" "$ROOT/backend/requirements.txt" "$BUILD/"
find "$BUILD" -name '__pycache__' -prune -exec rm -rf {} +
cd "$BUILD"

say "Cấu hình + deploy AgentCore Runtime ($NAME)"
agentcore configure -e agentcore_app.py -n "$NAME" -er "$AC_ROLE" -dt direct_code_deploy \
  -rt PYTHON_3_12 -dm -r "$REGION" -ni
# Thư mục build bị làm mới mỗi lần → toolkit không nhớ agent đã có → phải cho phép cập nhật khi trùng tên
agentcore deploy --auto-update-on-conflict

ARN=$(aws bedrock-agentcore-control list-agent-runtimes --region $REGION \
  --query "agentRuntimes[?agentRuntimeName=='$NAME'].agentRuntimeArn | [0]" --output text)
[ -n "$ARN" ] && [ "$ARN" != "None" ] || { echo "Không tìm thấy ARN của runtime"; exit 1; }
echo "Runtime ARN: $ARN"

say "Cho role Lambda quyền gọi agent (resource-based policy)"
pol() {
  printf '{"Version":"2012-10-17","Statement":[{"Sid":"LambdaInvoke","Effect":"Allow","Principal":{"AWS":"%s"},"Action":"bedrock-agentcore:InvokeAgentRuntime","Resource":"%s"}]}' "$LAMBDA_ROLE" "$1"
}
aws bedrock-agentcore-control put-resource-policy --region $REGION --resource-arn "$ARN" --policy "$(pol "$ARN")" >/dev/null
echo "policy trên runtime: OK"
RID=${ARN##*/}
for EP in $(aws bedrock-agentcore-control list-agent-runtime-endpoints --region $REGION --agent-runtime-id "$RID" \
    --query "runtimeEndpoints[].agentRuntimeEndpointArn" --output text 2>/dev/null); do
  aws bedrock-agentcore-control put-resource-policy --region $REGION --resource-arn "$EP" --policy "$(pol "$EP")" >/dev/null \
    && echo "policy trên endpoint ${EP##*/}: OK" || echo "(bỏ qua endpoint ${EP##*/})"
done

say "Thử gọi agent từ CloudShell"
pip3 install --quiet --upgrade boto3 >/dev/null 2>&1 || pip3 install --user --quiet --upgrade boto3 >/dev/null 2>&1 || true  # cần boto3 đủ mới để có client bedrock-agentcore
python3 - "$ARN" <<'PY' || echo "⚠️ Gọi thử thất bại — gửi toàn bộ kết quả cho Claude"
import json, sys, uuid, boto3
arn = sys.argv[1]
c = boto3.client("bedrock-agentcore", region_name="us-east-1")
payload = {"ct": "kiem-tra-khong-ton-tai", "text": "xin chào", "cau_hinh": {"TABLE_NAME": "phongtro-data"}}
r = c.invoke_agent_runtime(agentRuntimeArn=arn, runtimeSessionId="kiemtra-" + uuid.uuid4().hex,
                           payload=json.dumps(payload).encode(), contentType="application/json", accept="application/json")
body = json.loads(r["response"].read())
print("Agent trả lời:", body)
# Mong đợi: ok=false, loi="Không tìm thấy nhà trọ" → nghĩa là runtime chạy VÀ đọc được DynamoDB
print("✅ AgentCore chạy và đọc được DynamoDB" if "nhà trọ" in str(body.get("loi", "")) else "⚠️ Kết quả lạ")
PY

say "Lưu ARN và cập nhật Lambda"
if grep -q '^AGENT_RUNTIME_ARN=' "$ENV_FILE"; then
  sed -i "s|^AGENT_RUNTIME_ARN=.*|AGENT_RUNTIME_ARN=$ARN|" "$ENV_FILE"
else
  echo "AGENT_RUNTIME_ARN=$ARN" >> "$ENV_FILE"
fi
cd "$ROOT"
bash "$ROOT/infra/deploy.sh"

echo
echo "Xong. Chat trên giao diện sẽ chạy qua AgentCore (phản hồi có \"chay_tren\": \"agentcore\")."
echo "Muốn quay về chạy agent trong Lambda: xóa dòng AGENT_RUNTIME_ARN trong $ENV_FILE rồi chạy lại deploy.sh."

#!/usr/bin/env bash
# Đổi mô hình CHAT của trợ lý. Chạy trong CloudShell:
#   bash infra/doi_mo_hinh_chat.sh deepseek   # DeepSeek V4.1 Flash (hiểu tiếng Việt tốt hơn), lỗi / hết ngân sách → Nova Pro
#   bash infra/doi_mo_hinh_chat.sh nova       # Amazon Nova Pro
# Chỉ sửa MODEL_CHAT trong ~/.phongtro.env, không đụng API key. Sau đó chạy: bash infra/deploy_agentcore.sh

set -euo pipefail
ENV_FILE="$HOME/.phongtro.env"
[ -f "$ENV_FILE" ] || { echo "Chưa có $ENV_FILE — chạy bash infra/deploy.sh trước"; exit 1; }

case "${1:-}" in
  deepseek) MODEL="deepseek:flash"
            grep -qE '^DEEPSEEK_API_KEY=.+' "$ENV_FILE" || { echo "Chưa có DEEPSEEK_API_KEY — chạy bash infra/cau_hinh_deepseek.sh trước"; exit 1; } ;;
  nova)     MODEL="us.amazon.nova-pro-v1:0" ;;
  *)        echo "Dùng: bash infra/doi_mo_hinh_chat.sh deepseek|nova"; exit 1 ;;
esac

python3 - "$ENV_FILE" "$MODEL" <<'PY'
import sys
f, v = sys.argv[1:]
lines = [l for l in open(f).read().splitlines() if not l.startswith("MODEL_CHAT=")]
open(f, "w").write("\n".join(lines + [f"MODEL_CHAT={v}"]) + "\n")
PY
chmod 600 "$ENV_FILE"
grep '^MODEL_CHAT=' "$ENV_FILE"
echo "Tiếp theo: bash infra/deploy_agentcore.sh"

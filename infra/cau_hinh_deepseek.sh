#!/usr/bin/env bash
# Bật DeepSeek V4.1 Flash cho bước đọc ảnh đồng hồ. Chạy MỘT LẦN trong CloudShell:
#   bash infra/cau_hinh_deepseek.sh
# API key được nhập ẩn (không hiện, không lưu lịch sử lệnh) và chỉ ghi vào ~/.phongtro.env (quyền 600).
# Sau đó chạy: bash infra/deploy_agentcore.sh

set -euo pipefail
ENV_FILE="$HOME/.phongtro.env"
[ -f "$ENV_FILE" ] || { echo "Chưa có $ENV_FILE — chạy bash infra/deploy.sh trước"; exit 1; }

read -r -s -p "Dán DeepSeek API key rồi Enter: " KEY; echo
[ -n "$KEY" ] || { echo "Key trống, không đổi gì."; exit 1; }

dat() {  # dat TEN GIA_TRI — thay dòng nếu có, thêm nếu chưa có
  if grep -q "^$1=" "$ENV_FILE"; then
    python3 - "$ENV_FILE" "$1" "$2" <<'PY'
import sys
f, k, v = sys.argv[1:]
lines = open(f).read().splitlines()
open(f, "w").write("\n".join(f"{k}={v}" if l.startswith(k + "=") else l for l in lines) + "\n")
PY
  else
    echo "$1=$2" >> "$ENV_FILE"
  fi
}
dat DEEPSEEK_API_KEY "$KEY"
dat MODEL_VISION "deepseek:flash"
dat MODEL_VISION_2 "deepseek:flash-think"
dat MODEL_DINH_VI "deepseek:flash"
chmod 600 "$ENV_FILE"
echo "Đã lưu. Cấu hình đọc ảnh hiện tại:"
grep -E '^MODEL_(VISION|VISION_2|DINH_VI)=' "$ENV_FILE"
echo "DEEPSEEK_API_KEY=<đã đặt, ${#KEY} ký tự>"
echo "Tiếp theo: bash infra/deploy_agentcore.sh"

"""Cấu hình đọc từ biến môi trường của Lambda. Không bao giờ hard-code secret ở đây."""

from __future__ import annotations

import os


def _env(k: str, d: str = "") -> str:
    return os.environ.get(k, d)


TABLE_NAME = _env("TABLE_NAME")
BUCKET_NAME = _env("BUCKET_NAME")
REGION = _env("AWS_REGION", "us-east-1")
PUBLIC_WEB_URL = _env("PUBLIC_WEB_URL", "http://localhost:3000").rstrip("/")

# Mô hình: inference profile theo FAQ BTC. Chốt Nova 2 Lite sau benchmark 28/11 (12/12, nhanh nhất).
MODEL_CHAT = _env("MODEL_CHAT", "deepseek:flash")  # 02/12: DeepSeek hiểu tiếng Việt tốt hơn Nova; lỗi / hết ngân sách → Nova Pro
MODEL_VISION = _env("MODEL_VISION", "deepseek:flash")  # đọc ô lần 1 (đồng hồ)
# Đọc đồng hồ nhiều bước (app/vision.py): mô hình định vị khung số + mô hình đọc thứ hai để đối chiếu.
# Nova Lite giữ nhiều chi tiết ảnh hơn (≈2.700 token/ảnh so với ≈780 của Nova 2 Lite) nên dùng để định vị.
# Benchmark 10 ảnh thật 28/11: bộ DeepSeek (định vị flash, đọc flash + flash-think) tốt nhất: 3 đúng, 0 sai nguy hiểm.
MODEL_DINH_VI = _env("MODEL_DINH_VI", "deepseek:flash")
MODEL_VISION_2 = _env("MODEL_VISION_2", "deepseek:flash-think")  # trống = chỉ đọc 1 lần
# DeepSeek (ngoài AWS, đội tự trả tiền) — chỉ dùng đọc ảnh đồng hồ. Mã mô hình: "deepseek:flash" / "deepseek:flash-think".
DEEPSEEK_API_KEY = _env("DEEPSEEK_API_KEY")
DEEPSEEK_BUDGET_USD = float(_env("DEEPSEEK_BUDGET_USD", "1.8"))  # đội còn 2 USD → chừa 0,2
# Không có DeepSeek (thiếu key / hết tiền / lỗi) → đọc ảnh bằng bộ Nova này (benchmark 28/11: tốt nhất trong các bộ Nova)
ANH_DU_PHONG = ("us.amazon.nova-pro-v1:0", ["us.amazon.nova-pro-v1:0", "us.amazon.nova-2-lite-v1:0"])

# Có ARN → agent chạy trên AgentCore Runtime; trống hoặc lỗi → chạy ngay trong Lambda.
AGENT_RUNTIME_ARN = _env("AGENT_RUNTIME_ARN")

AUTH_SECRET = _env("AUTH_SECRET", "dev-secret-chi-dung-o-may-local")
SEPAY_API_KEY = _env("SEPAY_API_KEY")

# Bảo vệ ngân sách: tài khoản Sandbox bị khóa ở 20 USD và không xem được Billing.
BUDGET_USD = float(_env("BUDGET_USD", "10"))
# Mỗi nhà trọ / ngày. Một tin chat = 1–4 lượt gọi, một ảnh đồng hồ = 3 lượt → 80 chỉ đủ ~20 tin, giám khảo thử là hết.
# Tổng chi phí vẫn bị chặn bởi BUDGET_USD.
QUOTA_AI_CALLS_PER_DAY = int(_env("QUOTA_AI_CALLS_PER_DAY", "250"))

# Giá ước tính USD / 1 triệu token (input, output). Kiểm tra lại trên trang giá Bedrock.
# Thứ tự quan trọng: khớp chuỗi dài trước.
GIA_MO_HINH: list[tuple[str, float, float]] = [
    ("deepseek:", 0.30, 1.20),  # giá giờ cao điểm, không cache (bảng giá DeepSeek 11/2026)
    ("nova-2-lite", 0.33, 2.75),
    ("nova-micro", 0.035, 0.14),
    ("nova-lite", 0.06, 0.24),
    ("nova-pro", 0.80, 3.20),
]

# Cấu hình Lambda gửi kèm cho agent trên AgentCore (runtime không có biến môi trường riêng).
# MỘT danh sách dùng cho cả bên gửi và bên nhận: thêm biến mới thì chỉ thêm ở đây.
CAU_HINH_GUI_AGENT: dict[str, type] = {
    "TABLE_NAME": str, "BUCKET_NAME": str, "PUBLIC_WEB_URL": str,
    "MODEL_CHAT": str, "MODEL_VISION": str, "MODEL_VISION_2": str, "MODEL_DINH_VI": str,
    # Gửi nội bộ được vì chỉ role của Lambda gọi được runtime
    "DEEPSEEK_API_KEY": str, "DEEPSEEK_BUDGET_USD": float,
    "BUDGET_USD": float, "QUOTA_AI_CALLS_PER_DAY": int,
}


def cau_hinh_gui_agent() -> dict:
    return {k: globals()[k] for k in CAU_HINH_GUI_AGENT}


def ap_cau_hinh(cau_hinh: dict) -> None:
    """Áp cấu hình nhận được; bỏ qua khóa lạ và giá trị None."""
    for k, kieu in CAU_HINH_GUI_AGENT.items():
        if cau_hinh.get(k) is not None:
            globals()[k] = kieu(cau_hinh[k])


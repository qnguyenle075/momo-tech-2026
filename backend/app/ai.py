"""
Gọi Amazon Nova qua Bedrock, kèm bảo vệ ngân sách:
- Trước mỗi lần gọi: chặn nếu tổng chi phí ước tính vượt BUDGET_USD hoặc nhà trọ hết lượt trong ngày.
- Sau mỗi lần gọi: cộng dồn token và chi phí (micro-USD) vào DynamoDB.
Tài khoản Sandbox bị KHÓA ở 20 USD và không xem được Billing, nên đây là nguồn số liệu duy nhất.
"""

from __future__ import annotations

import json
import re
from typing import Any

from . import config
from . import ky as K
from .store import Store


class HetNganSach(Exception):
    pass


class HetLuot(Exception):
    pass


def gia(model_id: str) -> tuple[float, float]:
    for key, gin, gout in config.GIA_MO_HINH:
        if key in model_id:
            return gin, gout
    return 1.0, 4.0  # mô hình lạ: ước tính cao cho an toàn


def chi_phi_micro_usd(model_id: str, tin: int, tout: int) -> int:
    gin, gout = gia(model_id)
    return round(tin * gin + tout * gout)  # (token × USD/1M) = micro-USD


def bo_the_suy_nghi(text: str) -> str:
    """Nova hay chèn <thinking>...</thinking> và bọc câu trả lời trong <response>...</response>."""
    text = re.sub(r"<thinking>.*?</thinking>", "", text, flags=re.S)
    text = re.sub(r"</?response>", "", text)
    return text.strip()


def tach_json(text: str) -> dict | None:
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        v = json.loads(m.group(0))
        return v if isinstance(v, dict) else None
    except json.JSONDecodeError:
        return None


class AI:
    def __init__(self, store: Store, client: Any = None) -> None:
        self.s = store
        self._client = client

    @property
    def client(self):
        if self._client is None:
            import boto3

            self._client = boto3.client("bedrock-runtime", region_name=config.REGION)
        return self._client

    def tong_chi_phi(self) -> dict:
        c = self.s.counters("USAGE", "TOTAL")
        return {
            "usd_uoc_tinh": c.get("micro_usd", 0) / 1e6,
            "so_lan_goi": c.get("calls", 0),
            "token_vao": c.get("tin", 0),
            "token_ra": c.get("tout", 0),
            "nguong_usd": config.BUDGET_USD,
        }

    def _kiem_tra(self, ct: str) -> None:
        if self.s.counters("USAGE", "TOTAL").get("micro_usd", 0) >= config.BUDGET_USD * 1e6:
            raise HetNganSach("Hệ thống tạm dừng AI để bảo vệ ngân sách. Vui lòng thử lại sau.")
        hom_nay = K.now_vn().strftime("%Y-%m-%d")
        n = self.s.incr(f"CT#{ct}", f"QUOTA#{hom_nay}", {"calls": 1})["calls"]
        if n > config.QUOTA_AI_CALLS_PER_DAY:
            raise HetLuot("Nhà trọ này đã dùng hết lượt AI hôm nay. Bạn vẫn có thể thao tác thủ công.")

    def converse(self, ct: str, model_id: str, **kw) -> dict:
        self._kiem_tra(ct)
        r = self.client.converse(modelId=model_id, **kw)
        u = r.get("usage", {})
        tin, tout = int(u.get("inputTokens", 0)), int(u.get("outputTokens", 0))
        cost = chi_phi_micro_usd(model_id, tin, tout)
        delta = {"calls": 1, "tin": tin, "tout": tout, "micro_usd": cost}
        self.s.incr("USAGE", "TOTAL", delta)
        self.s.incr("USAGE", f"DAY#{K.now_vn():%Y-%m-%d}", delta)
        return r

    def hoi_json(self, ct: str, model_id: str, prompt: str, max_tokens: int = 400) -> dict | None:
        r = self.converse(
            ct, model_id,
            messages=[{"role": "user", "content": [{"text": prompt}]}],
            inferenceConfig={"maxTokens": max_tokens, "temperature": 0},
        )
        text = "".join(c.get("text", "") for c in r["output"]["message"]["content"])
        return tach_json(bo_the_suy_nghi(text))

    def doc_anh(self, ct: str, image: bytes, fmt: str = "jpeg") -> dict:
        """Đọc ảnh đồng hồ hoặc biên lai. Không đoán phòng — chủ trọ tự nói ảnh của phòng nào."""
        r = self.converse(
            ct, config.MODEL_VISION,
            messages=[{"role": "user", "content": [
                {"image": {"format": fmt, "source": {"bytes": image}}},
                {"text": PROMPT_DOC_ANH},
            ]}],
            inferenceConfig={"maxTokens": 400, "temperature": 0},
        )
        text = "".join(c.get("text", "") for c in r["output"]["message"]["content"])
        d = tach_json(bo_the_suy_nghi(text)) or {"loai": "khac", "ghi_chu": "Không đọc được ảnh"}
        for k in ("chi_so", "so_tien"):
            d[k] = _so_nguyen(d.get(k))
        try:
            d["do_tin_cay"] = max(0.0, min(1.0, float(d.get("do_tin_cay", 0))))
        except (TypeError, ValueError):
            d["do_tin_cay"] = 0.0
        return chuan_hoa_doc_anh(d)


NGUONG_CHUP_LAI = 0.6  # tin cậy dưới mức này: không dùng số, yêu cầu chụp lại


def chuan_hoa_doc_anh(d: dict) -> dict:
    """Quyết định bằng CODE (không tin mô hình) khi nào ảnh đồng hồ phải chụp lại."""
    d["can_chup_lai"] = bool(d.get("can_chup_lai"))
    if str(d.get("loai", "")).startswith("dong_ho"):
        if d.get("chi_so") is None or d["do_tin_cay"] < NGUONG_CHUP_LAI:
            d["can_chup_lai"] = True
        if d["can_chup_lai"]:
            d["chi_so"] = None  # không để con số không chắc chắn lọt vào bản nháp
            d["ly_do_chup_lai"] = d.get("ly_do_chup_lai") or "ảnh không đủ rõ để đọc chắc chắn"
    return d


def _so_nguyen(v) -> int | None:
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return int(v)
    digits = re.sub(r"[^\d]", "", str(v))
    return int(digits) if digits else None


PROMPT_DOC_ANH = """Bạn là công cụ đọc ảnh cho chủ phòng trọ ở Việt Nam. Xác định ảnh là gì và trích thông tin.
Chỉ trả về MỘT đối tượng JSON, không giải thích:
{
  "loai": "dong_ho_dien" | "dong_ho_nuoc" | "bien_lai" | "khac",
  "chi_so": <số nguyên hoặc null>,
  "can_chup_lai": <true nếu ảnh quá mờ / tối / bị che / chữ số đang lật nên KHÔNG đọc chắc chắn được, ngược lại false>,
  "ly_do_chup_lai": "<lý do ngắn nếu cần chụp lại, vd 'ảnh mờ', 'quá tối', 'bị tay che'; null nếu không>",
  "so_tien": <số nguyên VND hoặc null>,
  "thoi_gian": "<thời gian giao dịch trên biên lai hoặc null>",
  "noi_dung": "<nội dung chuyển khoản hoặc null>",
  "ma_giao_dich": "<mã giao dịch hoặc null>",
  "ngan_hang": "<tên ngân hàng hoặc ví hoặc null>",
  "dau_hieu_bat_thuong": "<mô tả nếu biên lai có dấu hiệu chỉnh sửa, font lệch, số liệu mâu thuẫn; null nếu không>",
  "do_tin_cay": <0 đến 1>
}
Quy tắc đọc đồng hồ:
- CHỈ đọc các chữ số trên nền TRẮNG hoặc ĐEN, từ trái sang phải. BỎ HOÀN TOÀN mọi ô/chữ số màu ĐỎ (đó là phần lẻ).
- Bỏ các số 0 ở đầu (vd 0801 → 801).
- Đồng hồ có thể bị xoay ngang/ngược: xoay lại trong đầu rồi đọc theo chiều chữ số.
- Đồng hồ điện ghi kWh; đồng hồ nước ghi m3.
- KHÔNG ĐƯỢC ĐOÁN. Nếu bất kỳ chữ số trắng/đen nào không đọc chắc chắn được thì đặt chi_so = null và can_chup_lai = true.
  Đọc sai một chữ số là tính sai tiền của người thuê.
Quy tắc biên lai: so_tien là số tiền chuyển (không phải số dư)."""

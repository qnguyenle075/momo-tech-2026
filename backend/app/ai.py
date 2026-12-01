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

    def deepseek_dung_duoc(self) -> bool:
        """DeepSeek là API ngoài, đội tự trả tiền (vài USD) → có key và còn ngân sách riêng mới dùng."""
        if not config.DEEPSEEK_API_KEY:
            return False
        return self.s.counters("USAGE", "DEEPSEEK").get("micro_usd", 0) < config.DEEPSEEK_BUDGET_USD * 1e6

    def converse(self, ct: str, model_id: str, **kw) -> dict:
        self._kiem_tra(ct)
        from . import deepseek

        ds = deepseek.la_deepseek(model_id)
        if ds:
            if not self.deepseek_dung_duoc():
                raise RuntimeError("DeepSeek không dùng được (thiếu key hoặc hết ngân sách riêng)")
            r = deepseek.converse(model_id, **kw)
        else:
            r = self.client.converse(modelId=model_id, **kw)
        u = r.get("usage", {})
        tin, tout = int(u.get("inputTokens", 0)), int(u.get("outputTokens", 0))
        cost = chi_phi_micro_usd(model_id, tin, tout)
        delta = {"calls": 1, "tin": tin, "tout": tout, "micro_usd": cost}
        # Ngân sách AWS (khóa ở 20 USD) và tiền DeepSeek của đội được đếm RIÊNG
        self.s.incr("USAGE", "DEEPSEEK" if ds else "TOTAL", delta)
        self.s.incr("USAGE", f"DAY#{K.now_vn():%Y-%m-%d}", delta)
        return r

    def bo_mo_hinh_anh(self) -> tuple[str, list[str]]:
        """(mô hình định vị, [mô hình đọc 1, đọc 2]); DeepSeek không dùng được → bộ Nova dự phòng."""
        from . import deepseek

        dinh_vi = config.MODEL_DINH_VI
        doc = [m for m in (config.MODEL_VISION, config.MODEL_VISION_2) if m]
        if any(deepseek.la_deepseek(m) for m in [dinh_vi, *doc]) and not self.deepseek_dung_duoc():
            return config.ANH_DU_PHONG
        return dinh_vi, doc

    def hoi_json(self, ct: str, model_id: str, prompt: str, max_tokens: int = 400) -> dict | None:
        r = self.converse(
            ct, model_id,
            messages=[{"role": "user", "content": [{"text": prompt}]}],
            inferenceConfig={"maxTokens": max_tokens, "temperature": 0},
        )
        text = "".join(c.get("text", "") for c in r["output"]["message"]["content"])
        return tach_json(bo_the_suy_nghi(text))

    def doc_bien_lai(self, ct: str, image: bytes, fmt: str = "jpeg") -> dict:
        """Đọc biên lai chuyển khoản người thuê gửi. Dùng mô hình định vị của bộ đọc ảnh (lỗi thì chuyển sang Nova).
        Chỉ ĐỌC; đối chiếu và quyết định do code + chủ trọ (biên lai làm giả được)."""
        from . import vision

        dinh_vi, _ = self.bo_mo_hinh_anh()
        kw = dict(
            messages=[{"role": "user", "content": [
                {"image": {"format": fmt, "source": {"bytes": image}}},
                {"text": vision.PROMPT_BIEN_LAI},
            ]}],
            inferenceConfig={"maxTokens": 500, "temperature": 0},
        )
        try:
            r = self.converse(ct, dinh_vi, **kw)
        except (HetNganSach, HetLuot):
            raise
        except Exception:
            if dinh_vi == config.ANH_DU_PHONG[0]:
                raise
            r = self.converse(ct, config.ANH_DU_PHONG[0], **kw)
        text = "".join(c.get("text", "") for c in r["output"]["message"]["content"])
        d = tach_json(bo_the_suy_nghi(text)) or {}
        d["so_tien"] = _so_nguyen(d.get("so_tien"))
        return d

    def doc_anh(self, ct: str, image: bytes, fmt: str = "jpeg") -> dict:
        """
        Đọc ảnh đồng hồ. Không đoán phòng — chủ trọ tự nói ảnh của phòng nào.
        Đồng hồ: định vị → cắt → hai mô hình đọc từng ô → đối chiếu (xem app/vision.py).
        """
        from . import vision

        dinh_vi, doc = self.bo_mo_hinh_anh()
        kw = dict(
            messages=[{"role": "user", "content": [
                {"image": {"format": fmt, "source": {"bytes": image}}},
                {"text": vision.PROMPT_DINH_VI},
            ]}],
            inferenceConfig={"maxTokens": 400, "temperature": 0},
        )
        try:
            r = self.converse(ct, dinh_vi, **kw)
        except (HetNganSach, HetLuot):
            raise
        except Exception:
            if dinh_vi == config.ANH_DU_PHONG[0]:
                raise
            dinh_vi, doc = config.ANH_DU_PHONG  # API ngoài lỗi → chuyển hẳn sang bộ Nova
            r = self.converse(ct, dinh_vi, **kw)
        text = "".join(c.get("text", "") for c in r["output"]["message"]["content"])
        d = tach_json(bo_the_suy_nghi(text)) or {"loai": "khac"}
        d["so_tien"] = _so_nguyen(d.get("so_tien"))
        try:
            d["do_tin_cay"] = max(0.0, min(1.0, float(d.get("do_tin_cay", 0))))
        except (TypeError, ValueError):
            d["do_tin_cay"] = 0.0
        if str(d.get("loai", "")).startswith("dong_ho"):
            d = vision.doc_dong_ho(self, ct, image, d, doc)
        else:
            d["chi_so"] = None
        return chuan_hoa_doc_anh(d)


NGUONG_CHUP_LAI = 0.6  # tin cậy dưới mức này: không dùng số, yêu cầu chụp lại


def chuan_hoa_doc_anh(d: dict) -> dict:
    """Quyết định bằng CODE (không tin mô hình) khi nào ảnh đồng hồ phải chụp lại."""
    d["can_chup_lai"] = bool(d.get("can_chup_lai"))
    if d.get("loai") != "bien_lai":  # đồng hồ, hoặc ảnh không nhận ra được là gì
        if d.get("chi_so") is None or d.get("do_tin_cay", 0) < NGUONG_CHUP_LAI:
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

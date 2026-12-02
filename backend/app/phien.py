"""
Phiên trò chuyện: mỗi cuộc trò chuyện với trợ lý là một phiên riêng (như ChatGPT). AI chỉ nhớ lịch sử của PHIÊN đang mở,
nên mở phiên mới là cách gỡ khi mô hình cứ chép lại câu sai trong lịch sử cũ (lỗi thật 01/12).

Khóa: CT#{ct} / PHIEN#{id}  →  {id, tieu_de, tao_luc, cap_nhat_luc, tin: [...], da_bao: [...]}
Dữ liệu cũ CT#{ct} / CHAT (một lịch sử chung) được chuyển thành một phiên khi liệt kê lần đầu.
"""

from __future__ import annotations

import re
import uuid

MAX_PHIEN = 30   # giữ 30 phiên gần nhất mỗi nhà trọ
MAX_TIN = 100    # tin lưu mỗi phiên để hiển thị (AI chỉ đọc 10 cặp gần nhất)
_ID = re.compile(r"^[a-f0-9]{12}$")


def hop_le(phien_id) -> bool:
    return bool(_ID.match(str(phien_id or "")))


def tieu_de_tu(text: str) -> str:
    t = re.sub(r"\s+", " ", text or "").strip()
    t = re.sub(r"\[Ảnh A\d+.*", "", t).strip() or "Ảnh đồng hồ"  # bỏ phần mô tả ảnh hệ thống chèn vào
    t = t.lower() if t.isupper() else t  # chủ trọ gõ IN HOA → tiêu đề dễ đọc
    t = t[:1].upper() + t[1:]
    return t if len(t) <= 48 else t[:46].rstrip() + "…"


def moi(text: str, luc: str) -> dict:
    return {"id": uuid.uuid4().hex[:12], "tieu_de": tieu_de_tu(text), "tao_luc": luc, "cap_nhat_luc": luc, "tin": [], "da_bao": []}


def _chuyen_du_lieu_cu(store, ct: str) -> None:
    cu = store.get(f"CT#{ct}", "CHAT")
    if cu is None:
        return
    if cu.get("tin"):
        p = moi("", "2026-11-30T00:00:00+07:00")
        p.update(tieu_de="Trò chuyện trước đây", tin=cu["tin"], da_bao=cu.get("da_bao") or [])
        store.put(f"CT#{ct}", f"PHIEN#{p['id']}", p)
    store.delete(f"CT#{ct}", "CHAT")


def danh_sach(store, ct: str) -> list[dict]:
    """Các phiên, mới nhất trước (không kèm nội dung tin)."""
    _chuyen_du_lieu_cu(store, ct)
    ds = sorted(store.query(f"CT#{ct}", "PHIEN#"), key=lambda p: p["cap_nhat_luc"], reverse=True)
    return [{"id": p["id"], "tieu_de": p["tieu_de"], "cap_nhat_luc": p["cap_nhat_luc"], "so_tin": len(p.get("tin") or [])}
            for p in ds]


def doc(store, ct: str, phien_id: str) -> dict | None:
    return store.get(f"CT#{ct}", f"PHIEN#{phien_id}") if hop_le(phien_id) else None


def luu(store, ct: str, p: dict) -> None:
    p["tin"] = p["tin"][-MAX_TIN:]
    store.put(f"CT#{ct}", f"PHIEN#{p['id']}", p)
    ds = store.query(f"CT#{ct}", "PHIEN#")
    if len(ds) > MAX_PHIEN:  # bỏ các phiên cũ nhất
        for cu in sorted(ds, key=lambda x: x["cap_nhat_luc"])[: len(ds) - MAX_PHIEN]:
            store.delete(f"CT#{ct}", f"PHIEN#{cu['id']}")


def gan_qr(store, ct: str, nhap_id: str, ma_hds: list[str]) -> None:
    """Duyệt bản nháp lập hóa đơn (trong chat hay ở trang Chờ duyệt): gắn mã QR các hóa đơn vừa lập vào đúng tin trợ lý đã
    soạn bản nháp đó, để mở lại cuộc trò chuyện vẫn thấy thẻ QR + link gửi người thuê."""
    if not ma_hds:
        return
    for p in store.query(f"CT#{ct}", "PHIEN#"):
        for t in p.get("tin") or []:
            if any(n.get("id") == nhap_id for n in t.get("nhap") or []):
                t["qr"] = list(dict.fromkeys([*(t.get("qr") or []), *ma_hds]))
                store.put(f"CT#{ct}", f"PHIEN#{p['id']}", p)
                return


def xoa(store, ct: str, phien_id: str) -> None:
    if hop_le(phien_id):
        store.delete(f"CT#{ct}", f"PHIEN#{phien_id}")

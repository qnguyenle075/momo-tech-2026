"""Tiền về (SePay / giả lập) và khớp bằng AI khi code không tự khớp được."""

from __future__ import annotations

import json

from . import config
from .ai import AI
from .service import LoiNghiepVu, Service


def tu_sepay(p: dict) -> dict | None:
    """Chuyển payload webhook SePay thành giao dịch nội bộ. Chỉ nhận tiền VÀO."""
    if p.get("transferType") != "in":
        return None
    return {
        "id": f"sepay-{p['id']}",
        "nguon": "sepay",
        "ngan_hang": p.get("gateway"),
        "so_tk": str(p.get("accountNumber") or ""),
        "thoi_gian": p.get("transactionDate") or "",
        "so_tien": int(p.get("transferAmount") or 0),
        "noi_dung": p.get("content") or "",
        "ma_tham_chieu": p.get("referenceCode"),
    }


def ai_de_xuat_khop(svc: Service, ai: AI, ct: str, gd: dict) -> dict | None:
    """Gợi ý giao dịch này trả cho hóa đơn nào. Tạo BẢN NHÁP; chủ trọ duyệt mới ghi thu."""
    no = svc.cong_no(ct)["chi_tiet"]
    if not no:
        return None
    ds = [{"ma_hd": x["ma_hd"], "phong": x["phong"], "ky": x["ky"], "nguoi_thue": x["ten"], "con_no": x["con_no"]}
          for x in no]
    prompt = f"""Chủ trọ vừa nhận một khoản chuyển khoản nhưng nội dung không có mã hóa đơn.
Giao dịch: số tiền {gd['so_tien']} VND, nội dung "{gd['noi_dung']}", thời gian {gd['thoi_gian']}.
Các hóa đơn còn nợ: {json.dumps(ds, ensure_ascii=False)}

Hãy đoán khoản tiền này trả cho hóa đơn nào (có thể một phần, hoặc gộp nhiều hóa đơn của cùng phòng).
Dựa vào tên người thuê, số phòng, số tiền trong nội dung. Không khớp được thì trả phan_bo rỗng.
Chỉ trả về JSON: {{"phan_bo": [{{"ma_hd": "...", "so_tien": <số nguyên>}}], "ly_do": "...", "do_tin_cay": <0..1>}}
Tổng so_tien trong phan_bo không được vượt {gd['so_tien']}."""
    kq = ai.hoi_json(ct, config.MODEL_CHAT, prompt)
    if not kq or not kq.get("phan_bo"):
        return None
    try:
        return svc.de_xuat_khop(
            ct, gd["id"], [{"ma_hd": str(x["ma_hd"]), "so_tien": int(x["so_tien"])} for x in kq["phan_bo"]],
            str(kq.get("ly_do", ""))[:200], float(kq.get("do_tin_cay", 0)),
        )
    except (LoiNghiepVu, KeyError, ValueError, TypeError):
        return None


def nhan_tien(svc: Service, ai: AI | None, ct: str, gd: dict) -> dict:
    gd = svc.xu_ly_giao_dich(ct, gd)
    nhap = None
    if gd["trang_thai"] == "chua_khop" and not gd.get("trung") and ai is not None:
        try:
            nhap = ai_de_xuat_khop(svc, ai, ct, gd)
        except Exception:  # AI lỗi / hết ngân sách: giao dịch vẫn được ghi, chủ trọ khớp tay
            nhap = None
    return {"giao_dich": gd, "ban_nhap": nhap}

"""Tiền về (SePay / giả lập). Khớp hoàn toàn bằng code, không dùng AI."""

from __future__ import annotations

from .service import Service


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


def nhan_tien(svc: Service, ct: str, gd: dict) -> dict:
    """Ghi nhận tiền về và khớp bằng code (mã hóa đơn trong nội dung). Không có mã → chủ trọ khớp tay."""
    return {"giao_dich": svc.xu_ly_giao_dich(ct, gd)}

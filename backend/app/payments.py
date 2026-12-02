"""Tiền về (giả lập trên tài khoản thử nghiệm). Khớp hoàn toàn bằng code, không dùng AI."""

from __future__ import annotations

from .service import Service


def nhan_tien(svc: Service, ct: str, gd: dict) -> dict:
    """Ghi nhận tiền về và khớp bằng code (mã hóa đơn trong nội dung). Không có mã → chủ trọ khớp tay."""
    return {"giao_dich": svc.xu_ly_giao_dich(ct, gd)}

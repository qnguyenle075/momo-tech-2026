"""Mã hóa đơn (nằm trong nội dung chuyển khoản VietQR) và token link công khai."""

from __future__ import annotations

import re
import secrets

# Bỏ các ký tự dễ nhầm: I, L, O, 0, 1
BANG_KY_TU = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
TIEN_TO = "TR"
DO_DAI = 6
_MAU = re.compile(rf"{TIEN_TO}[{BANG_KY_TU}]{{{DO_DAI}}}")


def tao_ma_hoa_don() -> str:
    return TIEN_TO + "".join(secrets.choice(BANG_KY_TU) for _ in range(DO_DAI))


def tao_token_link() -> str:
    """Token ngẫu nhiên, không đoán được, cho link /hoa-don/{token}."""
    return secrets.token_urlsafe(24)


def tim_ma_trong_noi_dung(noi_dung: str) -> list[str]:
    """
    Tìm mã hóa đơn trong nội dung chuyển khoản. Ngân hàng có thể chèn khoảng trắng,
    dấu chấm, gạch ngang hoặc đổi chữ hoa/thường, nên chuẩn hóa trước khi tìm.
    Trả về các mã duy nhất theo thứ tự xuất hiện.
    """
    gon = re.sub(r"[^A-Z0-9]", "", noi_dung.upper())
    thay = []
    for m in _MAU.findall(gon):
        if m not in thay:
            thay.append(m)
    return thay

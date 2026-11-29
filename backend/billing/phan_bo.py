"""Chia một khoản tiền về cho nhiều hóa đơn (trả gộp, khớp tay). Hàm thuần, số nguyên VND."""

from __future__ import annotations

from typing import Sequence

from .models import BillingError


def phan_bo_tien(so_tien: int, con_no: Sequence[tuple[str, int]]) -> tuple[list[tuple[str, int]], int]:
    """
    Chia `so_tien` lần lượt theo thứ tự `con_no` [(mã hóa đơn, số còn nợ)] — người gọi sắp sẵn (kỳ cũ trước).
    Mỗi hóa đơn nhận tối đa số còn nợ. Trả về (các phần > 0 theo thứ tự, phần dư).
    """
    if so_tien < 0:
        raise BillingError(f"Số tiền không được âm (nhận {so_tien})")
    con_lai = so_tien
    phan_bo: list[tuple[str, int]] = []
    for ma, no in con_no:
        if no < 0:
            raise BillingError(f"Số còn nợ của {ma} không được âm (nhận {no})")
        phan = min(no, con_lai)
        if phan > 0:
            phan_bo.append((ma, phan))
            con_lai -= phan
    return phan_bo, con_lai

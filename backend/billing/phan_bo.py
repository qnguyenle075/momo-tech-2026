"""Chia một khoản tiền về cho nhiều hóa đơn (trả gộp, khớp tay). Hàm thuần, số nguyên VND."""

from __future__ import annotations

from dataclasses import dataclass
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


@dataclass(frozen=True)
class KetQuaChiaTien:
    phan_bo: list[tuple[str, int]]  # (mã hóa đơn, số tiền ghi thu), chỉ phần > 0
    tong_no: int  # tổng còn nợ của các hóa đơn trước khi chia
    thieu: int  # tổng nợ − số tiền, nếu trả thiếu
    du: int  # phần tiền còn thừa sau khi trả hết nợ


def chia_tien_ve(so_tien: int, hoa_don: Sequence[tuple[str, int, int]]) -> KetQuaChiaTien:
    """
    hoa_don = [(mã, tổng, đã thu)] đã sắp sẵn (kỳ cũ trước). Hóa đơn thu dư coi như còn nợ 0.
    Gom mọi phép tính tiền của một lần khớp giao dịch vào đây để service không tự cộng trừ.
    """
    con_no = [(ma, max(0, tong - da_thu)) for ma, tong, da_thu in hoa_don]
    phan_bo, du = phan_bo_tien(so_tien, con_no)
    tong_no = sum(n for _, n in con_no)
    return KetQuaChiaTien(phan_bo=phan_bo, tong_no=tong_no, thieu=max(0, tong_no - so_tien), du=du)

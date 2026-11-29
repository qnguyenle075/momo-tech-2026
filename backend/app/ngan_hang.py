"""Danh sách ngân hàng (mã BIN theo NAPAS) để tạo VietQR, và tra tên ngân hàng chủ trọ gõ tự do."""

from __future__ import annotations

import re
import unicodedata

# (bin, tên hiển thị, các tên gọi khác đã chuẩn hóa)
NGAN_HANG: list[tuple[str, str, tuple[str, ...]]] = [
    ("970436", "Vietcombank", ("vcb", "ngoaithuong")),
    ("970415", "VietinBank", ("ctg", "viettinbank", "congthuong")),
    ("970418", "BIDV", ("dautuvaphattrien",)),
    ("970405", "Agribank", ("nongnghiep", "nongnghiepvaphattriennongthon")),
    ("970422", "MB Bank", ("mb", "mbbank", "quandoi")),
    ("970407", "Techcombank", ("tcb", "kythuong")),
    ("970416", "ACB", ("achau",)),
    ("970432", "VPBank", ("vpb", "vietnamthinhvuong")),
    ("970423", "TPBank", ("tpb", "tienphong")),
    ("970403", "Sacombank", ("stb", "saigonthuongtin")),
    ("970437", "HDBank", ("hdb", "phattrienthanhphohochiminh")),
    ("970441", "VIB", ("quocte",)),
    ("970443", "SHB", ("saigonhanoi",)),
    ("970448", "OCB", ("phuongdong",)),
    ("970426", "MSB", ("hanghai",)),
    ("970440", "SeABank", ("dongnama",)),
    ("970431", "Eximbank", ("xuatnhapkhau",)),
    ("970449", "LPBank", ("lienviet", "lienvietpostbank", "locphat")),
]


def bo_dau(s: str) -> str:
    """'Nguyễn Văn Đạt' → 'Nguyen Van Dat' (tên chủ tài khoản, nội dung chuyển khoản)."""
    s = unicodedata.normalize("NFD", s).replace("đ", "d").replace("Đ", "D")
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def _chuan_hoa(s: str) -> str:
    s = re.sub(r"[^a-z0-9]", "", bo_dau(s).lower())
    return s.removeprefix("nganhang") or s


def tim_ngan_hang(ten: str) -> tuple[str, str] | None:
    """'mb', 'Ngân hàng Quân Đội', 'vcb'... → (bin, tên hiển thị); không nhận ra → None."""
    k = _chuan_hoa(str(ten))
    for bin_, ten_hien, khac in NGAN_HANG:
        if k in (_chuan_hoa(ten_hien), *khac) or k == bin_:
            return bin_, ten_hien
    return None


def danh_sach() -> list[dict]:
    return [{"bin": b, "ten": t} for b, t, _ in NGAN_HANG]

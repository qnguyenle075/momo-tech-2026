"""Kiểu dữ liệu cho việc tính tiền. Mọi số tiền là số nguyên VND."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class BillingError(ValueError):
    """Dữ liệu đầu vào không hợp lệ để tính tiền."""


class CachTinhNuoc(str, Enum):
    THEO_KHOI = "theo_khoi"    # (chỉ số mới − cũ) × đơn giá
    THEO_NGUOI = "theo_nguoi"  # số người × đơn giá


class KieuLamTron(str, Enum):
    LEN = "len"
    XUONG = "xuong"
    GAN_NHAT = "gan_nhat"  # .5 làm tròn lên


@dataclass(frozen=True)
class PhiCoDinh:
    ten: str
    so_tien: int
    theo_nguoi: bool = False  # True: nhân với số người ở
    theo_so_luong: bool = False  # True: nhân với số lượng khai riêng cho từng phòng (vd số xe máy)
    don_vi: str = "chiếc"  # đơn vị khi theo_so_luong (chiếc, cái...)


@dataclass(frozen=True)
class BangGia:
    gia_phong: int                 # giá phòng mặc định / tháng
    don_gia_dien: int              # đồng / số (kWh)
    cach_tinh_nuoc: CachTinhNuoc
    don_gia_nuoc: int              # đồng / khối, hoặc đồng / người
    phi_co_dinh: tuple[PhiCoDinh, ...] = ()
    lam_tron_boi_so: int = 1       # 1 = không làm tròn; 1000 = làm tròn đến nghìn
    kieu_lam_tron: KieuLamTron = KieuLamTron.GAN_NHAT


@dataclass(frozen=True)
class ChiSo:
    cu: int
    moi: int


@dataclass(frozen=True)
class DieuChinh:
    mo_ta: str
    so_tien: int  # dương = cộng thêm, âm = trừ bớt


@dataclass(frozen=True)
class KyO:
    """Ở không trọn kỳ (vào/ra giữa tháng). Chỉ tiền phòng được tính theo ngày."""

    so_ngay_o: int
    so_ngay_trong_ky: int


@dataclass(frozen=True)
class DauVaoHoaDon:
    so_nguoi: int
    dien: ChiSo
    nuoc: ChiSo | None = None      # bắt buộc khi nước tính theo khối
    gia_phong: int | None = None   # ghi đè giá mặc định của bảng giá
    so_luong_phi: tuple[tuple[str, int], ...] = ()  # (tên phí, số lượng) cho phí theo_so_luong; thiếu = 0
    dieu_chinh: tuple[DieuChinh, ...] = ()
    ky_o: KyO | None = None


@dataclass(frozen=True)
class DongTien:
    ma: str
    mo_ta: str
    so_luong: int
    don_gia: int
    thanh_tien: int


@dataclass(frozen=True)
class HoaDonTinh:
    dong: tuple[DongTien, ...]
    tong: int

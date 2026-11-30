"""Tính hóa đơn tiền phòng. Hàm thuần: không gọi AI, không đọc DB, không dùng số thực."""

from __future__ import annotations

from .models import (
    BangGia,
    BillingError,
    CachTinhNuoc,
    DauVaoHoaDon,
    DongTien,
    HoaDonTinh,
    KieuLamTron,
)


def lam_tron(so_tien: int, boi_so: int, kieu: KieuLamTron) -> int:
    if boi_so < 1:
        raise BillingError("Bội số làm tròn phải >= 1")
    if boi_so == 1:
        return so_tien
    if kieu is KieuLamTron.LEN:
        return -(-so_tien // boi_so) * boi_so
    if kieu is KieuLamTron.XUONG:
        return (so_tien // boi_so) * boi_so
    return ((so_tien + boi_so // 2) // boi_so) * boi_so


def _chia_lam_tron(tu: int, mau: int) -> int:
    """tu / mau, làm tròn .5 lên, chỉ dùng số nguyên (tu, mau >= 0, mau > 0)."""
    return (2 * tu + mau) // (2 * mau)


def _kiem_tra_khong_am(**gia_tri: int) -> None:
    for ten, v in gia_tri.items():
        if v < 0:
            raise BillingError(f"{ten} không được âm (nhận {v})")


def _tieu_thu(ten: str, cu: int, moi: int) -> int:
    _kiem_tra_khong_am(**{f"chỉ số {ten} cũ": cu, f"chỉ số {ten} mới": moi})
    if moi < cu:
        raise BillingError(
            f"Chỉ số {ten} mới ({moi}) nhỏ hơn chỉ số cũ ({cu}). "
            "Kiểm tra lại ảnh hoặc ghi nhận việc thay đồng hồ."
        )
    return moi - cu


def tinh_hoa_don(bang_gia: BangGia, dau_vao: DauVaoHoaDon) -> HoaDonTinh:
    bg, dv = bang_gia, dau_vao
    _kiem_tra_khong_am(
        gia_phong=bg.gia_phong, don_gia_dien=bg.don_gia_dien, don_gia_nuoc=bg.don_gia_nuoc
    )
    if dv.so_nguoi < 1:
        raise BillingError("Số người ở phải >= 1")

    dong: list[DongTien] = []

    # Tiền phòng (tính theo ngày nếu ở không trọn kỳ)
    gia_phong = bg.gia_phong if dv.gia_phong is None else dv.gia_phong
    _kiem_tra_khong_am(gia_phong=gia_phong)
    if dv.ky_o is None:
        dong.append(DongTien("TIEN_PHONG", "Tiền phòng", 1, gia_phong, gia_phong))
    else:
        k = dv.ky_o
        if k.so_ngay_trong_ky < 1 or not 0 <= k.so_ngay_o <= k.so_ngay_trong_ky:
            raise BillingError("Số ngày ở phải nằm trong khoảng 0..số ngày của kỳ")
        tien = _chia_lam_tron(gia_phong * k.so_ngay_o, k.so_ngay_trong_ky)
        dong.append(
            DongTien(
                "TIEN_PHONG",
                f"Tiền phòng ({k.so_ngay_o}/{k.so_ngay_trong_ky} ngày)",
                k.so_ngay_o,
                gia_phong,
                tien,
            )
        )

    # Điện
    so_dien = _tieu_thu("điện", dv.dien.cu, dv.dien.moi)
    dong.append(
        DongTien(
            "DIEN",
            f"Điện ({dv.dien.cu} → {dv.dien.moi})",
            so_dien,
            bg.don_gia_dien,
            so_dien * bg.don_gia_dien,
        )
    )

    # Nước
    if bg.cach_tinh_nuoc is CachTinhNuoc.THEO_KHOI:
        if dv.nuoc is None:
            raise BillingError("Nước tính theo khối nhưng thiếu chỉ số nước")
        so_nuoc = _tieu_thu("nước", dv.nuoc.cu, dv.nuoc.moi)
        dong.append(
            DongTien(
                "NUOC",
                f"Nước ({dv.nuoc.cu} → {dv.nuoc.moi})",
                so_nuoc,
                bg.don_gia_nuoc,
                so_nuoc * bg.don_gia_nuoc,
            )
        )
    else:
        dong.append(
            DongTien(
                "NUOC",
                f"Nước ({dv.so_nguoi} người)",
                dv.so_nguoi,
                bg.don_gia_nuoc,
                dv.so_nguoi * bg.don_gia_nuoc,
            )
        )

    # Phí cố định: theo phòng (1), theo người (số người), hoặc theo số lượng khai riêng từng phòng (vd số xe máy)
    so_luong = dict(dv.so_luong_phi)
    for i, phi in enumerate(bg.phi_co_dinh, start=1):
        _kiem_tra_khong_am(**{f"phí {phi.ten}": phi.so_tien})
        if phi.theo_so_luong:
            sl = so_luong.get(phi.ten, 0)
            _kiem_tra_khong_am(**{f"số lượng {phi.ten}": sl})
            if sl == 0:
                continue  # phòng không dùng (vd không có xe) → không có dòng này
            mo_ta = f"{phi.ten} ({sl} {phi.don_vi})"
        elif phi.theo_nguoi:
            sl, mo_ta = dv.so_nguoi, f"{phi.ten} ({dv.so_nguoi} người)"
        else:
            sl, mo_ta = 1, phi.ten
        dong.append(DongTien(f"PHI_{i}", mo_ta, sl, phi.so_tien, sl * phi.so_tien))

    # Điều chỉnh đã được chủ trọ duyệt
    for i, dc in enumerate(dv.dieu_chinh, start=1):
        dong.append(DongTien(f"DIEU_CHINH_{i}", dc.mo_ta, 1, dc.so_tien, dc.so_tien))

    tong_truoc = sum(d.thanh_tien for d in dong)
    if tong_truoc < 0:
        raise BillingError(f"Tổng hóa đơn âm ({tong_truoc}). Kiểm tra lại các khoản điều chỉnh.")

    tong = lam_tron(tong_truoc, bg.lam_tron_boi_so, bg.kieu_lam_tron)
    if tong != tong_truoc:
        chenh = tong - tong_truoc
        dong.append(DongTien("LAM_TRON", "Làm tròn", 1, chenh, chenh))

    return HoaDonTinh(dong=tuple(dong), tong=tong)

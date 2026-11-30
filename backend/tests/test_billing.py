import pytest

from billing import (
    BangGia,
    BillingError,
    CachTinhNuoc,
    ChiSo,
    DauVaoHoaDon,
    DieuChinh,
    KieuLamTron,
    KyO,
    PhiCoDinh,
    kiem_tra_chi_so,
    lam_tron,
    chia_tien_ve,
    phan_bo_tien,
    tao_ma_hoa_don,
    tim_ma_trong_noi_dung,
    tinh_hoa_don,
)

BG = BangGia(
    gia_phong=2_500_000,
    don_gia_dien=3_500,
    cach_tinh_nuoc=CachTinhNuoc.THEO_NGUOI,
    don_gia_nuoc=100_000,
    phi_co_dinh=(PhiCoDinh("Wifi", 50_000), PhiCoDinh("Rác", 20_000, theo_nguoi=True)),
)


def _dong(hd, ma):
    return next(d for d in hd.dong if d.ma == ma)


def test_hoa_don_co_ban():
    hd = tinh_hoa_don(BG, DauVaoHoaDon(so_nguoi=2, dien=ChiSo(1200, 1350)))
    assert _dong(hd, "TIEN_PHONG").thanh_tien == 2_500_000
    assert _dong(hd, "DIEN").thanh_tien == 150 * 3_500
    assert _dong(hd, "NUOC").thanh_tien == 200_000
    assert _dong(hd, "PHI_1").thanh_tien == 50_000
    assert _dong(hd, "PHI_2").thanh_tien == 40_000
    assert hd.tong == 2_500_000 + 525_000 + 200_000 + 50_000 + 40_000
    assert hd.tong == sum(d.thanh_tien for d in hd.dong)


def test_nuoc_theo_khoi():
    bg = BangGia(2_000_000, 3_500, CachTinhNuoc.THEO_KHOI, 15_000)
    hd = tinh_hoa_don(bg, DauVaoHoaDon(1, ChiSo(10, 20), nuoc=ChiSo(100, 106)))
    assert _dong(hd, "NUOC").thanh_tien == 90_000


def test_nuoc_theo_khoi_thieu_chi_so():
    bg = BangGia(2_000_000, 3_500, CachTinhNuoc.THEO_KHOI, 15_000)
    with pytest.raises(BillingError):
        tinh_hoa_don(bg, DauVaoHoaDon(1, ChiSo(10, 20)))


def test_chi_so_giam_bao_loi():
    with pytest.raises(BillingError, match="nhỏ hơn"):
        tinh_hoa_don(BG, DauVaoHoaDon(1, ChiSo(500, 499)))


def test_ghi_de_gia_phong_va_dieu_chinh():
    hd = tinh_hoa_don(
        BG,
        DauVaoHoaDon(
            1,
            ChiSo(0, 0),
            gia_phong=3_000_000,
            dieu_chinh=(DieuChinh("Trừ tiền sửa vòi", -200_000), DieuChinh("Thêm xe", 100_000)),
        ),
    )
    assert _dong(hd, "TIEN_PHONG").thanh_tien == 3_000_000
    assert hd.tong == 3_000_000 + 0 + 100_000 + 50_000 + 20_000 - 200_000 + 100_000


def test_tong_am_bao_loi():
    with pytest.raises(BillingError, match="âm"):
        tinh_hoa_don(BG, DauVaoHoaDon(1, ChiSo(0, 0), dieu_chinh=(DieuChinh("x", -10_000_000),)))


def test_tinh_theo_ngay():
    hd = tinh_hoa_don(BG, DauVaoHoaDon(1, ChiSo(0, 0), ky_o=KyO(so_ngay_o=15, so_ngay_trong_ky=30)))
    assert _dong(hd, "TIEN_PHONG").thanh_tien == 1_250_000
    # 2.500.000 × 10 / 31 = 806.451,6 → 806.452
    hd = tinh_hoa_don(BG, DauVaoHoaDon(1, ChiSo(0, 0), ky_o=KyO(10, 31)))
    assert _dong(hd, "TIEN_PHONG").thanh_tien == 806_452


def test_lam_tron_co_dong_rieng():
    bg = BangGia(2_000_000, 3_456, CachTinhNuoc.THEO_NGUOI, 0, lam_tron_boi_so=1_000)
    hd = tinh_hoa_don(bg, DauVaoHoaDon(1, ChiSo(0, 1)))  # 2.003.456
    assert hd.tong == 2_003_000
    assert _dong(hd, "LAM_TRON").thanh_tien == -456
    assert hd.tong == sum(d.thanh_tien for d in hd.dong)


@pytest.mark.parametrize(
    "so,kieu,kq",
    [
        (2_003_456, KieuLamTron.GAN_NHAT, 2_003_000),
        (2_003_500, KieuLamTron.GAN_NHAT, 2_004_000),
        (2_003_001, KieuLamTron.LEN, 2_004_000),
        (2_003_999, KieuLamTron.XUONG, 2_003_000),
        (2_003_000, KieuLamTron.LEN, 2_003_000),
    ],
)
def test_lam_tron(so, kieu, kq):
    assert lam_tron(so, 1_000, kieu) == kq


def test_kiem_tra_chi_so():
    assert kiem_tra_chi_so(100, 90)[0].ma == "CHI_SO_GIAM"
    assert kiem_tra_chi_so(100, 100)[0].ma == "KHONG_DOI"
    # tiêu thụ 200 > 2 × trung bình 90
    assert kiem_tra_chi_so(100, 300, [80, 90, 100])[0].ma == "TANG_DOT_BIEN"
    assert kiem_tra_chi_so(100, 200, [80, 90, 100]) == []
    # tăng gấp đôi nhưng lượng nhỏ → không cảnh báo
    assert kiem_tra_chi_so(0, 12, [4, 5, 6]) == []


def test_ma_hoa_don():
    ma = tao_ma_hoa_don()
    assert len(ma) == 8 and ma.startswith("TR")
    assert tim_ma_trong_noi_dung(f"NGUYEN VAN A chuyen tien {ma}") == [ma]
    # ngân hàng chèn dấu cách / chữ thường
    assert tim_ma_trong_noi_dung(f"ck {ma[:4].lower()} {ma[4:]}") == [ma]
    assert tim_ma_trong_noi_dung("ck tien phong a tuan") == []


def test_phan_bo_du_tien_hai_hoa_don():
    assert phan_bo_tien(5_000_000, [("TRA", 2_000_000), ("TRB", 3_000_000)]) == (
        [("TRA", 2_000_000), ("TRB", 3_000_000)], 0)


def test_phan_bo_thieu_tra_cu_truoc():
    assert phan_bo_tien(2_500_000, [("TRA", 2_000_000), ("TRB", 3_000_000)]) == (
        [("TRA", 2_000_000), ("TRB", 500_000)], 0)


def test_phan_bo_thua():
    assert phan_bo_tien(3_100_000, [("TRA", 3_000_000)]) == ([("TRA", 3_000_000)], 100_000)


def test_phan_bo_bo_qua_hoa_don_het_no():
    assert phan_bo_tien(100_000, [("TRA", 0), ("TRB", 50_000)]) == ([("TRB", 50_000)], 50_000)


def test_phan_bo_so_am_bao_loi():
    with pytest.raises(BillingError):
        phan_bo_tien(-1, [("TRA", 10)])
    with pytest.raises(BillingError):
        phan_bo_tien(10, [("TRA", -1)])


def test_chia_tien_ve_thieu_va_du():
    kq = chia_tien_ve(2_500_000, [("TRA", 2_000_000, 0), ("TRB", 3_000_000, 1_000_000)])
    assert kq.phan_bo == [("TRA", 2_000_000), ("TRB", 500_000)]
    assert kq.thieu == 1_500_000 and kq.du == 0 and kq.tong_no == 4_000_000


def test_chia_tien_ve_thua():
    kq = chia_tien_ve(3_100_000, [("TRA", 3_000_000, 0)])
    assert kq.phan_bo == [("TRA", 3_000_000)] and kq.du == 100_000 and kq.thieu == 0


def test_chia_tien_ve_hoa_don_da_thu_du():
    kq = chia_tien_ve(500_000, [("TRA", 3_000_000, 3_000_000)])
    assert kq.phan_bo == [] and kq.tong_no == 0 and kq.du == 500_000


# ---------- phí theo số lượng (vd gửi xe máy theo số chiếc) ----------

BG_XE = BangGia(
    2_500_000, 3_500, CachTinhNuoc.THEO_NGUOI, 100_000,
    phi_co_dinh=(PhiCoDinh("Wifi", 50_000), PhiCoDinh("Gửi xe", 100_000, theo_so_luong=True)),
)


def test_phi_theo_so_luong_nhan_so_chiec():
    hd = tinh_hoa_don(BG_XE, DauVaoHoaDon(1, ChiSo(100, 200), so_luong_phi=(("Gửi xe", 3),)))
    xe = _dong(hd, "PHI_2")
    assert (xe.so_luong, xe.don_gia, xe.thanh_tien, xe.mo_ta) == (3, 100_000, 300_000, "Gửi xe (3 chiếc)")
    assert hd.tong == sum(d.thanh_tien for d in hd.dong)


def test_phi_theo_so_luong_khong_co_xe_thi_khong_co_dong():
    hd = tinh_hoa_don(BG_XE, DauVaoHoaDon(1, ChiSo(100, 200)))
    assert all(d.ma != "PHI_2" for d in hd.dong)


def test_phi_theo_so_luong_am_bao_loi():
    with pytest.raises(BillingError):
        tinh_hoa_don(BG_XE, DauVaoHoaDon(1, ChiSo(100, 200), so_luong_phi=(("Gửi xe", -1),)))

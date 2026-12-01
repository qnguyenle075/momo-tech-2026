"""Trả phòng giữ nguyên hóa đơn của người cũ (lỗi thật 01/12: hóa đơn bị tính lại theo phòng trống, có thể bị người mới đè)."""

import pytest

from app.seed import dung_kich_ban
from app.service import Service
from app.store import MemoryStore


@pytest.fixture
def svc():
    s = Service(MemoryStore())
    dung_kich_ban(s, "ct1", "co_du_lieu")
    return s


def _chot_va_lap(svc, ma, them=80):
    moc = svc.moc_truoc("ct1", svc.ky_hien_tai(), ma, "dien")
    svc.duyet_nhap("ct1", svc.de_xuat_chi_so("ct1", ma, "dien", moc + them)["id"])
    svc.duyet_nhap("ct1", svc.de_xuat_lap_hoa_don("ct1", phongs=[ma])["id"])
    return svc.hoa_don("ct1", svc.ky_hien_tai(), ma)


def test_tra_phong_khong_doi_hoa_don_nguoi_cu_va_nguoi_moi_co_hoa_don_rieng(svc):
    cu = _chot_va_lap(svc, "P3")  # Lê Hoàng Cường, 3 người, chưa trả
    svc.duyet_nhap("ct1", svc.de_xuat_cap_nhat_phong("ct1", "P3", {"tra_phong": True})["id"])
    ky = svc.ky_hien_tai()
    assert svc.hoa_don("ct1", ky, "P3") is None  # phòng trống: không còn "hóa đơn tháng của phòng"
    _, giu = svc.tra_hoa_don_theo_ma(cu["ma_hd"])
    assert giu["nguoi_cu"] and giu["tong"] == cu["tong"] and giu["ten_nguoi_thue"] == cu["ten_nguoi_thue"]
    assert svc.tra_hoa_don_theo_token(cu["token"])[1]["ma_hd"] == cu["ma_hd"]  # link người cũ vẫn mở được
    assert any(x["ma_hd"] == cu["ma_hd"] for x in svc.cong_no("ct1")["chi_tiet"])  # vẫn trong sổ nợ

    # người mới vào cùng kỳ, lập hóa đơn: KHÔNG đè hóa đơn người cũ
    svc.duyet_nhap("ct1", svc.de_xuat_cap_nhat_phong("ct1", "P3", {"ten_nguoi_thue": "Người Mới", "so_nguoi": 1})["id"])
    svc.duyet_nhap("ct1", svc.de_xuat_lap_hoa_don("ct1", phongs=["P3"])["id"])
    moi = svc.hoa_don("ct1", ky, "P3")
    assert moi["ma_hd"] != cu["ma_hd"] and moi["ten_nguoi_thue"] == "Người Mới"
    assert svc.tra_hoa_don_theo_ma(cu["ma_hd"])[1]["tong"] == cu["tong"]

    # người cũ trả nợ sau khi đã dọn đi: ghi thu đúng hóa đơn của họ
    svc.ghi_thu("ct1", cu["ma_hd"], cu["tong"])
    assert svc.tra_hoa_don_theo_ma(cu["ma_hd"])[1]["trang_thai"] == "da_thu"
    assert svc.hoa_don("ct1", ky, "P3")["trang_thai"] == "chua_thu"

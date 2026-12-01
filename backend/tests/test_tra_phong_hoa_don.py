"""Trả phòng (quyết định 01/12): chỉ khi đã trả đủ tiền; duyệt thì xóa mọi hóa đơn của phòng, chỉ giữ chỉ số công tơ."""

import pytest

from app.seed import dung_kich_ban
from app.service import LoiNghiepVu, Service
from app.store import MemoryStore


@pytest.fixture
def svc():
    s = Service(MemoryStore())
    dung_kich_ban(s, "ct1", "co_du_lieu")  # P2 còn nợ tháng 10; P3 đã trả đủ
    return s


def _cua(svc, ma):
    return [h for h in svc.hoa_dons("ct1") if h["phong"] == ma]


def test_con_no_thi_khong_cho_tra_phong(svc):
    with pytest.raises(LoiNghiepVu, match="còn nợ 2.873.000đ"):
        svc.de_xuat_cap_nhat_phong("ct1", "P2", {"tra_phong": True})


def test_tra_du_roi_tra_phong_xoa_het_hoa_don_giu_chi_so(svc):
    cu = _cua(svc, "P3")
    assert cu and all(h["trang_thai"] == "da_thu" for h in cu)
    chi_so_truoc = svc.chi_so_truoc("ct1", svc.ky_hien_tai(), "P3", "dien")
    d = svc.de_xuat_cap_nhat_phong("ct1", "P3", {"tra_phong": True})
    assert f"{len(cu)} hóa đơn cũ" in d["mo_ta"] and "giữ chỉ số" in d["mo_ta"]
    assert _cua(svc, "P3")  # chưa duyệt thì chưa xóa
    svc.duyet_nhap("ct1", d["id"])
    assert _cua(svc, "P3") == []
    for h in cu:  # mã chuyển khoản và link cũng không còn
        assert svc.tra_hoa_don_theo_ma(h["ma_hd"]) is None and svc.tra_hoa_don_theo_token(h["token"]) is None
    r = svc.phong("ct1", "P3")
    assert r["ten_nguoi_thue"] is None
    assert svc.chi_so_truoc("ct1", svc.ky_hien_tai(), "P3", "dien") == chi_so_truoc  # chỉ số giữ nguyên


def test_lap_hoa_don_sau_khi_soan_nhap_tra_phong_thi_chan_khi_duyet(svc):
    d = svc.de_xuat_cap_nhat_phong("ct1", "P3", {"tra_phong": True})
    moc = svc.moc_truoc("ct1", svc.ky_hien_tai(), "P3", "dien")
    svc.duyet_nhap("ct1", svc.de_xuat_chi_so("ct1", "P3", "dien", moc + 50)["id"])
    svc.duyet_nhap("ct1", svc.de_xuat_lap_hoa_don("ct1", phongs=["P3"])["id"])  # hóa đơn mới, chưa trả
    with pytest.raises(LoiNghiepVu, match="còn nợ"):
        svc.duyet_nhap("ct1", d["id"])
    assert svc.phong("ct1", "P3")["ten_nguoi_thue"]  # không đổi gì

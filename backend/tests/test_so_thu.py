"""Sổ thu: mọi khoản tiền đã nhận, chỉ thêm; không mất khi trả phòng xóa hóa đơn."""

import pytest

from app.seed import dung_kich_ban
from app.service import Service
from app.store import MemoryStore
from tests.tro_giup import call, tai_khoan_thu


@pytest.fixture
def svc():
    s = Service(MemoryStore())
    dung_kich_ban(s, "ct1", "co_du_lieu")  # tiền mẫu về ngày 05 của tháng 9 và tháng 10
    return s


def test_giao_dich_mau_ghi_so_thu_theo_ngay_tien_ve(svc):
    thu = svc.so_thu("ct1")
    assert thu and all(x["nguon"] == "chuyen_khoan" for x in thu)
    assert {x["luc"][:10][-2:] for x in thu} == {"05"}  # ngày tiền về, không phải lúc chạy seed
    k10 = [x for x in thu if x["ky"] == "2026-10"]
    assert sum(x["so_tien"] for x in k10) == sum(h["da_thu"] for h in svc.hoa_dons("ct1", "2026-10"))


def test_moi_nguon_va_huy_deu_vao_so(svc):
    p2 = next(h for h in svc.hoa_dons("ct1") if h["phong"] == "P2" and h["tong"] > h["da_thu"])
    svc.ghi_thu("ct1", p2["ma_hd"], 1_000_000, nguon="tien_mat")
    svc.huy_thu_hoa_don("ct1", p2["ma_hd"])
    moi = [x for x in svc.so_thu("ct1") if x["ma_hd"] == p2["ma_hd"]]
    assert sorted(x["so_tien"] for x in moi) == [-1_000_000, 1_000_000]
    assert {x["nguon"] for x in moi} == {"tien_mat", "huy"}
    assert moi[0]["khoan"].startswith("Tiền phòng tháng")


def test_tra_phong_xoa_hoa_don_nhung_so_thu_con(svc):
    truoc = [x for x in svc.so_thu("ct1") if x["phong"] == "P3"]
    assert truoc
    svc.duyet_nhap("ct1", svc.de_xuat_cap_nhat_phong("ct1", "P3", {"tra_phong": True})["id"])
    assert [h for h in svc.hoa_dons("ct1") if h["phong"] == "P3"] == []
    assert [x for x in svc.so_thu("ct1") if x["phong"] == "P3"] == truoc
    assert truoc[0]["ten_nguoi_thue"] == "Lê Hoàng Cường"  # tên người cũ vẫn ghi trong sổ


def test_loc_theo_ngay(svc):
    t10 = svc.so_thu("ct1", "2026-10-01", "2026-10-31")
    assert t10 and all(x["luc"].startswith("2026-10") for x in t10)
    assert svc.so_thu("ct1", "2027-01-01", "2027-01-31") == []


def test_chep_so_thu_cho_du_lieu_cu(svc):
    # giả lập dữ liệu có trước khi có sổ thu: xóa sổ và cờ, đọc lại thì chép từ lịch sử thu của hóa đơn
    for sk in svc.s.keys("CT#ct1"):
        if sk.startswith("THU#") or sk == "SOTHU#CHEP":
            svc.s.delete("CT#ct1", sk)
    tong_hd = sum(h["da_thu"] for h in svc.hoa_dons("ct1"))
    assert sum(x["so_tien"] for x in svc.so_thu("ct1")) == tong_hd
    assert len(svc.so_thu("ct1")) == len(svc.so_thu("ct1"))  # chỉ chép một lần


def test_api(ctx):
    app, _ = ctx
    tok = tai_khoan_thu(app)
    st, r = call(app, "GET", "/api/so-thu", token=tok, q={"tu": "2026-10-01", "den": "2026-10-31"})
    assert st == 200 and r["thu"]
    assert call(app, "GET", "/api/so-thu", token=tok, q={"tu": "10/2026"})[0] == 400

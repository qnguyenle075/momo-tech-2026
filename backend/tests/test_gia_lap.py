"""Dựng giao dịch giả lập cho tài khoản thử nghiệm (không qua HTTP)."""

import pytest

from app.seed import dung_kich_ban, tao_giao_dich_gia_lap
from app.service import LoiNghiepVu, Service
from app.store import MemoryStore


@pytest.fixture
def svc():
    s = Service(MemoryStore())
    dung_kich_ban(s, "ct1", "co_du_lieu")
    return s


def _no(svc, phong):
    return [x for x in svc.cong_no("ct1")["chi_tiet"] if x["phong"] == phong]


@pytest.mark.parametrize("kieu,co_ma", [("dung_ma", True), ("thieu", True), ("khong_ma", False)])
def test_noi_dung_va_so_tien_theo_kieu(svc, kieu, co_ma):
    x = _no(svc, "P2")[0]
    gd = tao_giao_dich_gia_lap(svc, "ct1", kieu, "2")  # "2" → P2
    assert gd["nguon"] == "gia_lap" and gd["id"].startswith("gialap-")
    assert (x["ma_hd"] in gd["noi_dung"]) is co_ma
    assert gd["so_tien"] == (x["con_no"] - 200_000 if kieu == "thieu" else x["con_no"])
    assert "TRAN THI BINH" in gd["noi_dung"]  # tên bỏ dấu


def test_kieu_la_va_phong_het_no(svc):
    with pytest.raises(LoiNghiepVu, match="không hợp lệ"):
        tao_giao_dich_gia_lap(svc, "ct1", "lon_xon")
    with pytest.raises(LoiNghiepVu, match="Không còn hóa đơn"):
        tao_giao_dich_gia_lap(svc, "ct1", "dung_ma", "P1")


def test_chi_dung_giao_dich_chua_ghi(svc):
    tao_giao_dich_gia_lap(svc, "ct1", "dung_ma")
    assert [g for g in svc.giao_dichs("ct1") if g["nguon"] == "gia_lap"] == []  # chỉ dựng dữ liệu, chưa ghi nhận

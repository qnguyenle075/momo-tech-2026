"""Quy tắc chỉ số nằm ở tầng nghiệp vụ: mọi đường ghi chỉ số từ ẢNH đều bị chặn nếu số vô lý."""

import pytest

from app.seed import dung_kich_ban
from app.service import LoiNghiepVu, Service
from app.store import MemoryStore


@pytest.fixture
def svc():
    s = Service(MemoryStore())
    dung_kich_ban(s, "ct1", "co_du_lieu")
    return s


def _truoc(svc, ma="P3"):
    return svc.chi_so_truoc("ct1", svc.ky_hien_tai(), ma, "dien")


@pytest.mark.parametrize("lech", [-100, 100_000])  # nhỏ hơn kỳ trước / tăng đột biến
def test_so_tu_anh_vo_ly_bi_chan(svc, lech):
    truoc = _truoc(svc)
    with pytest.raises(LoiNghiepVu, match="không hợp lý") as e:
        svc.de_xuat_chi_so("ct1", "P3", "dien", truoc + lech, anh_key="ct1/anh/x.jpg")
    assert str(truoc) in str(e.value) and "gõ lại số đúng" in str(e.value)
    assert svc.nhaps("ct1") == []


def test_so_go_tay_giam_thi_tu_choi(svc):
    with pytest.raises(LoiNghiepVu, match="NHỎ HƠN"):
        svc.de_xuat_chi_so("ct1", "P3", "dien", _truoc(svc) - 100)


def test_so_go_tay_tang_dot_bien_van_tao_nhap_kem_canh_bao(svc):
    d = svc.de_xuat_chi_so("ct1", "P3", "dien", _truoc(svc) + 5000)
    assert d["canh_bao"][0]["ma"] == "TANG_DOT_BIEN"


def test_so_tu_anh_hop_ly_tao_nhap(svc):
    d = svc.de_xuat_chi_so("ct1", "phòng 3", "dien", _truoc(svc) + 88, anh_key="ct1/anh/x.jpg")
    assert d["payload"]["anh_key"] == "ct1/anh/x.jpg"


def test_loc_chi_so_hop_ly(svc):
    truoc = _truoc(svc)
    assert svc.loc_chi_so_hop_ly("ct1", "P3", "dien", [truoc - 1, truoc + 88, truoc + 100_000]) == [truoc + 88]

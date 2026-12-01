"""Hủy ghi thu: phòng chưa trả mà sổ ghi đã thu (ghi nhầm tay, khớp nhầm giao dịch)."""

import pytest

from app.seed import dung_kich_ban
from app.service import LoiNghiepVu, Service
from app.store import MemoryStore
from tests.fakes import goi_tool, tra_loi
from tests.tro_giup import call, duyet_het, tai_khoan_thu


@pytest.fixture
def svc():
    s = Service(MemoryStore())
    dung_kich_ban(s, "ct1", "co_du_lieu")  # tháng 10: P1 đã thu đủ qua giao dịch mẫu; P2 chưa trả
    return s


def _hd(svc, ma, ky=None):
    hds = sorted((h for h in svc.hoa_dons("ct1", ky) if h["phong"] == ma), key=lambda h: h["ky"], reverse=True)
    return hds[0]


def test_huy_khoan_ghi_tay(svc):
    p2 = _hd(svc, "P2")
    svc.ghi_thu("ct1", p2["ma_hd"], p2["tong"] - p2["da_thu"])  # ghi nhầm "đã thu tiền mặt"
    assert _hd(svc, "P2")["trang_thai"] == "da_thu"
    d = svc.de_xuat_huy_thu("ct1", "P2")
    assert d["loai"] == "huy_thu" and not d["canh_bao"]
    assert _hd(svc, "P2")["trang_thai"] == "da_thu"  # chưa duyệt thì chưa đổi
    svc.duyet_nhap("ct1", d["id"])
    h = _hd(svc, "P2")
    assert h["da_thu"] == 0 and h["trang_thai"] == "chua_thu"


def test_huy_khoan_khop_tu_giao_dich_tra_giao_dich_ve_chua_khop(svc):
    p1 = _hd(svc, "P1")
    [gd_id] = [k for k in svc.cac_khoan_da_thu(p1) if k]
    d = svc.de_xuat_huy_thu("ct1", "P1")
    assert d["canh_bao"] and "CHUYỂN KHOẢN" in d["canh_bao"][0]["thong_diep"]
    svc.duyet_nhap("ct1", d["id"])
    h = _hd(svc, "P1")
    assert h["da_thu"] == 0 and h["trang_thai"] == "chua_thu"
    gd = svc.s.get("CT#ct1", f"GD#{gd_id}")
    assert gd["trang_thai"] == "chua_khop" and gd["phan_bo"] == []
    # khớp lại được ở trang Tiền về
    svc.khop_tay("ct1", gd_id, [h["ma_hd"]])
    assert _hd(svc, "P1")["trang_thai"] == "da_thu"


def test_khong_co_gi_de_huy(svc):
    # P2 tháng 10 chưa trả đồng nào; tháng 9 đã trả nhưng không nói tháng thì KHÔNG được hủy tháng 9
    with pytest.raises(LoiNghiepVu, match="chưa thu đồng nào"):
        svc.de_xuat_huy_thu("ct1", "P2")
    ky9 = min(h["ky"] for h in svc.hoa_dons("ct1"))
    assert svc.de_xuat_huy_thu("ct1", "P2", ky9)["payload"]["ky"] == ky9  # nói rõ tháng thì được


def test_nut_tren_trang_hoa_don(ctx):
    app, _ = ctx
    tok = tai_khoan_thu(app)
    _, s = call(app, "GET", "/api/state", token=tok)
    p1 = sorted((h for h in s["hoa_don"] if h["phong"] == "P1"), key=lambda h: h["ky"])[-1]
    st, r = call(app, "POST", f"/api/hoa-don/{p1['ma_hd']}/huy-thu", {}, tok)
    assert st == 200 and r["hoa_don"]["trang_thai"] == "chua_thu"


def test_tro_ly_huy_ghi_thu(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(goi_tool("huy_ghi_thu", {"phong": "P1"}), tra_loi("Em đã soạn bản nháp hủy ghi thu P1, anh bấm Duyệt nhé."))
    st, r = call(app, "POST", "/api/chat", {"text": "phòng 1 chưa thanh toán đâu, ghi nhầm rồi"}, tok)
    assert st == 200 and [n["loai"] for n in r["ban_nhap"]] == ["huy_thu"]
    duyet_het(app, tok)
    _, s = call(app, "GET", "/api/state", token=tok)
    p1 = sorted((h for h in s["hoa_don"] if h["phong"] == "P1"), key=lambda h: h["ky"])[-1]
    assert p1["trang_thai"] == "chua_thu"

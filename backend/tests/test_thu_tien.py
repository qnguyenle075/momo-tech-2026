"""Ghi thu tiền qua trợ lý (bản nháp chờ duyệt) và chặn nhầm "trả tiền" thành "trả phòng".

Lỗi thật 01/12/2026: chủ trọ nhắn "phòng 3 trả tiền đủ", trợ lý không có công cụ ghi thu nên tạo bản nháp
TRẢ PHÒNG (xóa người thuê P3).
"""

import pytest

from app.agent import noi_tra_phong
from app.seed import dung_kich_ban
from app.service import LoiNghiepVu, Service
from app.store import MemoryStore
from tests.fakes import goi_tool, tra_loi
from tests.tro_giup import call, duyet_het, tai_khoan_thu


@pytest.fixture
def svc():
    s = Service(MemoryStore())
    dung_kich_ban(s, "ct1", "co_du_lieu")  # P2 nợ 2.873.000đ, P5 nợ 500.000đ (tháng 10/2026)
    return s


def _no(svc, ma):
    return sum(h["tong"] - h["da_thu"] for h in svc.hoa_dons("ct1") if h["phong"] == ma)


# ---------- service ----------

def test_tra_du_khong_noi_so_tien_thu_het_so_no(svc):
    d = svc.de_xuat_thu_tien("ct1", "P2")
    assert d["loai"] == "thu_tien" and "2.873.000đ" in d["mo_ta"] and "trả đủ" in d["mo_ta"]
    assert _no(svc, "P2") == 2_873_000  # chưa duyệt thì chưa thu
    svc.duyet_nhap("ct1", d["id"])
    assert _no(svc, "P2") == 0


def test_tra_mot_phan(svc):
    d = svc.de_xuat_thu_tien("ct1", "P2", 1_000_000)
    assert "còn nợ 1.873.000đ" in d["mo_ta"]
    svc.duyet_nhap("ct1", d["id"])
    assert _no(svc, "P2") == 1_873_000


def test_tra_qua_so_no_bi_tu_choi(svc):
    with pytest.raises(LoiNghiepVu, match="chỉ còn nợ"):
        svc.de_xuat_thu_tien("ct1", "P5", 600_000)


def test_phong_khong_no_bi_tu_choi(svc):
    with pytest.raises(LoiNghiepVu, match="không còn nợ"):
        svc.de_xuat_thu_tien("ct1", "P3")


def test_tien_ve_truoc_khi_duyet_khong_thu_trung(svc):
    d = svc.de_xuat_thu_tien("ct1", "P5")
    hd = next(h for h in svc.hoa_dons("ct1") if h["phong"] == "P5" and h["tong"] > h["da_thu"])
    svc.ghi_thu("ct1", hd["ma_hd"], 500_000)  # tiền về tự khớp trước khi chủ trọ bấm duyệt
    kq = svc.duyet_nhap("ct1", d["id"])
    assert "không còn gì để thu" in kq["ket_qua"]
    hd = svc.tra_hoa_don_theo_ma(hd["ma_hd"])[1]
    assert hd["da_thu"] == hd["tong"]  # không thu quá


# ---------- nhận ra câu nói trả phòng ----------

@pytest.mark.parametrize("cau", ["phòng 3 trả tiền đủ", "P2 trả hết rồi", "phòng 5 đóng tiền rồi", "P2 chuyển khoản rồi",
                                 "phòng 1 trả 2 triệu"])
def test_cau_tra_tien_khong_phai_tra_phong(cau):
    assert not noi_tra_phong(cau)


@pytest.mark.parametrize("cau", ["phòng 3 trả phòng", "bạn Tí dọn đi rồi", "P2 chuyển đi cuối tháng", "phòng 4 không ở nữa",
                                 "đổi người thuê phòng 2", "xóa thông tin người ở phòng 1"])
def test_cau_tra_phong(cau):
    assert noi_tra_phong(cau)


# ---------- agent ----------

def test_tro_ly_chan_tra_phong_khi_chu_tro_noi_tra_tien(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(
        goi_tool("cap_nhat_phong", {"phong": "P2", "tra_phong": True}),  # mô hình hiểu sai như lỗi thật
        goi_tool("ghi_thu_tien", {"phong": "P2"}),  # đọc lỗi rồi gọi đúng công cụ
        tra_loi("Em đã tạo bản nháp ghi thu 2.873.000đ cho P2, anh bấm Duyệt nhé."),
    )
    st, r = call(app, "POST", "/api/chat", {"text": "phòng 2 trả tiền đủ"}, tok)
    assert st == 200, r
    assert [n["loai"] for n in r["ban_nhap"]] == ["thu_tien"]
    loi = bedrock.calls[1]["messages"][-1]["content"][0]["toolResult"]
    assert loi["status"] == "error" and "ghi_thu_tien" in str(loi)
    duyet_het(app, tok)
    _, s = call(app, "GET", "/api/state", token=tok)
    p2 = next(p for p in s["phong"] if p["ma"] == "P2")
    assert p2["ten_nguoi_thue"]  # người thuê vẫn còn
    assert all(h["da_thu"] >= h["tong"] for h in s["hoa_don"] if h["phong"] == "P2")


def test_tra_phong_that_van_tao_nhap(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(goi_tool("cap_nhat_phong", {"phong": "P4", "tra_phong": True}), tra_loi("Đã tạo bản nháp, anh bấm Duyệt."))
    st, r = call(app, "POST", "/api/chat", {"text": "phòng 4 trả phòng rồi"}, tok)
    assert st == 200, r
    assert [n["loai"] for n in r["ban_nhap"]] == ["cap_nhat_phong"]

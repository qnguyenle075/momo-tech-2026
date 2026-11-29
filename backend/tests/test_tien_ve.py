"""Khớp tiền về bằng code: theo mã hóa đơn (một hoặc nhiều mã), khớp tay, bỏ qua. Không gọi AI."""

import inspect
import uuid

import pytest

from app import payments
from app.seed import dung_kich_ban
from app.service import LoiNghiepVu, Service
from app.store import MemoryStore


def _gd(noi_dung: str, so_tien: int, id: str | None = None) -> dict:
    return {"id": id or f"t-{uuid.uuid4().hex[:8]}", "nguon": "sepay", "ngan_hang": "MB", "so_tk": "1",
            "thoi_gian": "2026-11-29 10:00:00", "so_tien": so_tien, "noi_dung": noi_dung, "ma_tham_chieu": None}


@pytest.fixture
def svc():
    s = Service(MemoryStore())
    dung_kich_ban(s, "ct1", "co_du_lieu")
    dung_kich_ban(s, "ct2", "co_du_lieu")
    # P2 của ct1: nợ kỳ trước (kịch bản co_du_lieu) + lập thêm hóa đơn kỳ hiện tại → nợ 2 kỳ
    ky = s.ky_hien_tai()
    d = s.de_xuat_chi_so("ct1", "P2", "dien", s.chi_so_truoc("ct1", ky, "P2", "dien") + 80)
    s.duyet_nhap("ct1", d["id"])
    assert s._luu_hoa_don("ct1", ky, "P2")
    return s


def _no_p2(svc, ct="ct1"):
    """Hóa đơn còn nợ của P2, kỳ cũ trước."""
    return sorted((h for h in svc.hoa_dons(ct) if h["phong"] == "P2" and h["tong"] > h["da_thu"]), key=lambda h: h["ky"])


def _hd(svc, ma_hd):
    return svc.tra_hoa_don_theo_ma(ma_hd)[1]


def test_mot_ma_khop_ngay(svc):
    cu = _no_p2(svc)[0]
    gd = svc.xu_ly_giao_dich("ct1", _gd(f"{cu['ma_hd']} chuyen tien", cu["tong"]))
    assert gd["trang_thai"] == "da_khop" and gd["hoa_don"] == [cu["ma_hd"]]
    assert gd["khop_boi"] == "ma_hoa_don"
    assert _hd(svc, cu["ma_hd"])["trang_thai"] == "da_thu"


def test_hai_ma_tra_gop_cu_truoc(svc):
    cu, moi = _no_p2(svc)
    # ghi mã kỳ mới trước trong nội dung: code vẫn phải trả kỳ cũ trước
    gd = svc.xu_ly_giao_dich("ct1", _gd(f"{moi['ma_hd']} {cu['ma_hd']}", cu["tong"] + moi["tong"]))
    assert gd["trang_thai"] == "da_khop"
    assert gd["phan_bo"] == [{"ma_hd": cu["ma_hd"], "so_tien": cu["tong"]}, {"ma_hd": moi["ma_hd"], "so_tien": moi["tong"]}]
    assert _hd(svc, cu["ma_hd"])["trang_thai"] == "da_thu" and _hd(svc, moi["ma_hd"])["trang_thai"] == "da_thu"


def test_hai_ma_tra_thieu(svc):
    cu, moi = _no_p2(svc)
    gd = svc.xu_ly_giao_dich("ct1", _gd(f"{cu['ma_hd']} {moi['ma_hd']}", cu["tong"] + moi["tong"] - 200_000))
    assert _hd(svc, cu["ma_hd"])["trang_thai"] == "da_thu"
    assert _hd(svc, moi["ma_hd"])["trang_thai"] == "thu_mot_phan"
    assert "Trả thiếu 200.000đ" in gd["ghi_chu"]


def test_tra_thua(svc):
    cu = _no_p2(svc)[0]
    gd = svc.xu_ly_giao_dich("ct1", _gd(cu["ma_hd"], cu["tong"] + 100_000))
    assert _hd(svc, cu["ma_hd"])["da_thu"] == cu["tong"]
    assert "Trả thừa 100.000đ" in gd["ghi_chu"]


def test_khong_ma_de_chua_khop(svc):
    truoc = {h["ma_hd"]: h["da_thu"] for h in svc.hoa_dons("ct1")}
    gd = svc.xu_ly_giao_dich("ct1", _gd("TRAN THI BINH ck tien phong 2", 3_000_000))
    assert gd["trang_thai"] == "chua_khop" and gd["hoa_don"] == []
    assert {h["ma_hd"]: h["da_thu"] for h in svc.hoa_dons("ct1")} == truoc


def test_ma_cua_nha_tro_khac_bi_bo_qua(svc):
    la = _no_p2(svc, "ct2")[0]
    gd = svc.xu_ly_giao_dich("ct1", _gd(la["ma_hd"], la["tong"]))
    assert gd["trang_thai"] == "chua_khop"
    assert _hd(svc, la["ma_hd"])["da_thu"] == la["da_thu"]


def test_hoa_don_da_thu_du(svc):
    cu = _no_p2(svc)[0]
    svc.xu_ly_giao_dich("ct1", _gd(cu["ma_hd"], cu["tong"]))
    gd = svc.xu_ly_giao_dich("ct1", _gd(cu["ma_hd"], cu["tong"]))
    assert gd["trang_thai"] == "chua_khop" and "đã thu đủ" in gd["ghi_chu"]
    assert _hd(svc, cu["ma_hd"])["da_thu"] == cu["tong"]


def test_gui_trung_khong_ghi_hai_lan(svc):
    cu = _no_p2(svc)[0]
    svc.xu_ly_giao_dich("ct1", _gd("khong co ma", cu["tong"], id="sepay-1"))
    svc.khop_tay("ct1", "sepay-1", [cu["ma_hd"]])
    gd = svc.xu_ly_giao_dich("ct1", _gd("khong co ma", cu["tong"], id="sepay-1"))  # SePay gửi lại
    assert gd.get("trung") and gd["trang_thai"] == "da_khop"
    assert _hd(svc, cu["ma_hd"])["da_thu"] == cu["tong"]


def test_khop_tay(svc):
    cu, moi = _no_p2(svc)
    svc.xu_ly_giao_dich("ct1", _gd("ck tien phong", cu["tong"] + moi["tong"], id="g1"))
    gd = svc.khop_tay("ct1", "g1", [moi["ma_hd"], cu["ma_hd"]])
    assert gd["trang_thai"] == "da_khop" and gd["khop_boi"] == "chu_tro"
    assert [p["ma_hd"] for p in gd["phan_bo"]] == [cu["ma_hd"], moi["ma_hd"]]
    assert _hd(svc, moi["ma_hd"])["trang_thai"] == "da_thu"


def test_khop_tay_hai_lan_bao_loi(svc):
    cu = _no_p2(svc)[0]
    svc.xu_ly_giao_dich("ct1", _gd("ck", cu["tong"], id="g1"))
    svc.khop_tay("ct1", "g1", [cu["ma_hd"]])
    with pytest.raises(LoiNghiepVu, match="đã được xử lý"):
        svc.khop_tay("ct1", "g1", [cu["ma_hd"]])


def test_khop_tay_danh_sach_rong_va_ma_la(svc):
    svc.xu_ly_giao_dich("ct1", _gd("ck", 100_000, id="g1"))
    with pytest.raises(LoiNghiepVu, match="ít nhất một"):
        svc.khop_tay("ct1", "g1", [])
    with pytest.raises(LoiNghiepVu, match="Không tìm thấy hóa đơn"):
        svc.khop_tay("ct1", "g1", ["TRZZZZZZ"])
    with pytest.raises(LoiNghiepVu, match="Không tìm thấy hóa đơn"):
        svc.khop_tay("ct1", "g1", [_no_p2(svc, "ct2")[0]["ma_hd"]])
    with pytest.raises(LoiNghiepVu, match="Không tìm thấy giao dịch"):
        svc.khop_tay("ct2", "g1", [_no_p2(svc, "ct2")[0]["ma_hd"]])


def test_khop_tay_hoa_don_het_no_bao_loi(svc):
    cu = _no_p2(svc)[0]
    svc.xu_ly_giao_dich("ct1", _gd(cu["ma_hd"], cu["tong"]))
    svc.xu_ly_giao_dich("ct1", _gd("ck", 100_000, id="g1"))
    with pytest.raises(LoiNghiepVu, match="không còn nợ"):
        svc.khop_tay("ct1", "g1", [cu["ma_hd"]])


def test_bo_qua_roi_khop_tay_bao_loi(svc):
    cu = _no_p2(svc)[0]
    svc.xu_ly_giao_dich("ct1", _gd("tien an trua", 50_000, id="g1"))
    assert svc.bo_qua_giao_dich("ct1", "g1")["trang_thai"] == "bo_qua"
    with pytest.raises(LoiNghiepVu, match="đã được xử lý"):
        svc.khop_tay("ct1", "g1", [cu["ma_hd"]])
    with pytest.raises(LoiNghiepVu, match="đã được xử lý"):
        svc.bo_qua_giao_dich("ct1", "g1")


def test_nhan_tien_khong_goi_ai():
    assert list(inspect.signature(payments.nhan_tien).parameters) == ["svc", "ct", "gd"]
    assert not hasattr(payments, "ai_de_xuat_khop")


def test_khop_tay_loi_giua_chung_khong_tra_hai_lan(svc, monkeypatch):
    """Lỗi sau khi đã ghi thu nhưng trước khi lưu giao dịch → bấm khớp lại không được ghi thu lần hai."""
    cu = _no_p2(svc)[0]
    svc.xu_ly_giao_dich("ct1", _gd("ck", cu["tong"], id="g1"))
    put_goc = svc.s.put

    def put_loi(pk, sk, item):
        if sk == "GD#g1":
            raise RuntimeError("Lambda hết giờ")
        return put_goc(pk, sk, item)

    monkeypatch.setattr(svc.s, "put", put_loi)
    with pytest.raises(RuntimeError):
        svc.khop_tay("ct1", "g1", [cu["ma_hd"]])
    monkeypatch.setattr(svc.s, "put", put_goc)
    with pytest.raises(LoiNghiepVu, match="đã được xử lý"):
        svc.khop_tay("ct1", "g1", [cu["ma_hd"]])
    assert _hd(svc, cu["ma_hd"])["da_thu"] == cu["tong"]


def test_tu_khop_loi_giua_chung_thi_khong_khop_tay_duoc(svc, monkeypatch):
    """Webhook đã ghi thu theo mã nhưng chết trước khi lưu trạng thái → chủ trọ không khớp tay thêm lần nữa."""
    cu = _no_p2(svc)[0]
    put_goc = svc.s.put

    def put_loi(pk, sk, item):
        if sk == "GD#g2" and item.get("trang_thai") == "da_khop":
            raise RuntimeError("Lambda hết giờ")
        return put_goc(pk, sk, item)

    monkeypatch.setattr(svc.s, "put", put_loi)
    with pytest.raises(RuntimeError):
        svc.xu_ly_giao_dich("ct1", _gd(cu["ma_hd"], cu["tong"], id="g2"))
    monkeypatch.setattr(svc.s, "put", put_goc)
    with pytest.raises(LoiNghiepVu, match="đã được xử lý"):
        svc.khop_tay("ct1", "g2", [cu["ma_hd"]])
    assert _hd(svc, cu["ma_hd"])["da_thu"] == cu["tong"]


def test_tra_thua_nhieu_ma(svc):
    cu, moi = _no_p2(svc)
    gd = svc.xu_ly_giao_dich("ct1", _gd(f"{cu['ma_hd']} {moi['ma_hd']}", cu["tong"] + moi["tong"] + 50_000))
    assert _hd(svc, cu["ma_hd"])["da_thu"] == cu["tong"] and _hd(svc, moi["ma_hd"])["da_thu"] == moi["tong"]
    assert "Trả thừa 50.000đ" in gd["ghi_chu"]


def test_giao_dich_0d_khong_ghi_la_da_thu_du(svc):
    cu = _no_p2(svc)[0]
    gd = svc.xu_ly_giao_dich("ct1", _gd(cu["ma_hd"], 0))
    assert gd["trang_thai"] == "chua_khop" and "đã thu đủ" not in gd["ghi_chu"] and "0đ" in gd["ghi_chu"]


def test_duyet_ban_nhap_loai_cu_bao_loi_ro_rang(svc):
    svc.s.put("CT#ct1", "NHAP#abc123", {"id": "abc123", "loai": "khop_giao_dich", "payload": {}, "mo_ta": "",
                                        "canh_bao": [], "tao_luc": "2026-11-28T10:00:00"})
    with pytest.raises(LoiNghiepVu, match="Hủy"):
        svc.duyet_nhap("ct1", "abc123")

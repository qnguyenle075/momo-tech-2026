"""Hợp đồng thuê phòng: AI chỉ điền ngày, thời hạn, cọc; chủ trọ duyệt; CCCD chủ trọ không bao giờ tới AI."""

import json

import pytest

from app import auth
from app.seed import dung_kich_ban
from app.service import LoiNghiepVu, Service
from app.store import MemoryStore
from tests.fakes import goi_tool, tra_loi
from tests.tro_giup import call, duyet_het, tai_khoan_thu

CCCD = "079123456789"


@pytest.fixture
def svc():
    s = Service(MemoryStore())
    dung_kich_ban(s, "ct1", "co_du_lieu")
    return s


def test_soan_duyet_luu_hop_dong(svc):
    svc.cai_chu_tro("ct1", {"ho_ten": "Nguyễn Văn Chủ", "cccd": CCCD, "dia_chi": "Quận 3"})
    d = svc.de_xuat_hop_dong("ct1", "P3", "2026-12-01", 12, 5_600_000)
    assert d["loai"] == "hop_dong" and "30/11/2027" in d["mo_ta"] and d["canh_bao"] == []
    assert svc.hop_dongs("ct1") == []  # chưa duyệt thì chưa có
    svc.duyet_nhap("ct1", d["id"])
    [h] = svc.hop_dongs("ct1")
    assert h["ma"] == "P3" and h["ten_nguoi_thue"] == "Lê Hoàng Cường" and h["gia_phong"] == 2_800_000  # giá riêng của P3
    assert h["ngay_ket_thuc"] == "2027-11-30" and h["chu_tro"]["cccd"] == CCCD
    svc.xoa_hop_dong("ct1", h["id"])
    assert svc.hop_dongs("ct1") == []


def test_kiem_tra_dau_vao(svc):
    with pytest.raises(LoiNghiepVu, match="12 chữ số"):
        svc.cai_chu_tro("ct1", {"cccd": "123"})
    with pytest.raises(LoiNghiepVu, match="YYYY-MM-DD"):
        svc.de_xuat_hop_dong("ct1", "P1", "01/12/2026", 12, 0)
    with pytest.raises(LoiNghiepVu, match="Thời hạn"):
        svc.de_xuat_hop_dong("ct1", "P1", "2026-12-01", 0, 0)
    d = svc.de_xuat_hop_dong("ct1", "P1", "2026-01-31", 1, 0)  # 31/01 + 1 tháng → 28/02, lùi 1 ngày
    assert d["payload"]["ngay_ket_thuc"] == "2026-02-27" and d["canh_bao"][0]["ma"] == "THIEU_CHU_TRO"


def test_tro_ly_soan_hop_dong_va_cccd_khong_toi_ai(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    call(app, "POST", "/api/chu-tro", {"ho_ten": "Nguyễn Văn Chủ", "cccd": CCCD}, tok)
    bedrock.them(
        goi_tool("soan_hop_dong", {"phong": "P1", "ngay_bat_dau": "2026-12-01", "thoi_han_thang": 6, "tien_coc": 3_000_000}),
        tra_loi("Em đã soạn hợp đồng P1, anh bấm Duyệt nhé."),
    )
    st, r = call(app, "POST", "/api/chat", {"text": "làm hợp đồng phòng 1 từ 1/12, 6 tháng, cọc 3 triệu"}, tok)
    assert st == 200 and [n["loai"] for n in r["ban_nhap"]] == ["hop_dong"]
    assert CCCD not in json.dumps(bedrock.calls, ensure_ascii=False)  # mọi thứ gửi cho mô hình
    duyet_het(app, tok)
    _, s = call(app, "GET", "/api/state", token=tok)
    assert len(s["hop_dong"]) == 1 and s["nha_tro"]["chu_tro"]["cccd"] == CCCD and auth.doc_token(tok)


def test_them_nguoi_thue_roi_hop_dong_cung_luot_va_the_trong_chat(ctx):
    """Lỗi thật 02/12: phòng trống, trợ lý chỉ thêm người thuê rồi quên hợp đồng. Giờ gọi cả hai trong một lượt → nối tiếp;
    hợp đồng mang mã của bản nháp nên khung chat mở đúng trước và sau khi duyệt."""
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    svc, ct = app.svc, auth.doc_token(tok)
    for h in svc.hoa_dons(ct):
        if h["phong"] == "P3" and h["tong"] > h["da_thu"]:
            svc.ghi_thu(ct, h["ma_hd"], h["tong"] - h["da_thu"])
    svc.duyet_nhap(ct, svc.de_xuat_cap_nhat_phong(ct, "P3", {"tra_phong": True})["id"])
    bedrock.them(
        goi_tool("cap_nhat_phong", {"phong": "P3", "ten_nguoi_thue": "Nguyễn Văn Hoa", "sdt": "0900000099"}),
        goi_tool("soan_hop_dong", {"phong": "P3", "ngay_bat_dau": "2026-12-02", "thoi_han_thang": 6, "tien_coc": 3_000_000,
                                   "ngay_thu_tien": 1}),
        tra_loi("Em đã soạn người thuê và hợp đồng P3, anh duyệt bản hợp đồng là duyệt luôn người thuê."),
    )
    st, r = call(app, "POST", "/api/chat", {"text": "Nguyễn Văn Hoa, 0900000099, cọc 3tr, 6 tháng từ 2/12, thu ngày 1"}, tok)
    assert st == 200 and [n["loai"] for n in r["ban_nhap"]] == ["cap_nhat_phong", "hop_dong"]
    nhap_hd = r["ban_nhap"][1]
    assert nhap_hd["phu_thuoc"] == [r["ban_nhap"][0]["id"]]
    _, p = call(app, "GET", f"/api/phien/{r['phien']}", token=tok)
    assert p["tin"][-1]["hop_dong"] == [nhap_hd["id"]]  # thẻ "Xem hợp đồng" khi mở lại cuộc trò chuyện
    call(app, "POST", f"/api/nhap/{nhap_hd['id']}/duyet", {}, tok)
    _, s = call(app, "GET", "/api/state", token=tok)
    [h] = s["hop_dong"]
    assert h["id"] == nhap_hd["id"] and h["ten_nguoi_thue"] == "Nguyễn Văn Hoa" and h["ngay_thu_tien"] == 1


def test_khong_tu_dien_thong_tin_hop_dong():
    """Lỗi thật 02/12: chủ trọ chỉ nhắn "lập hợp đồng cho phòng 2", mô hình tự điền từ 01/12, 12 tháng, cọc 0đ."""
    from datetime import date

    from app.agent import thieu_thong_tin_hop_dong as thieu

    nay = date(2026, 12, 2)
    a = {"ngay_bat_dau": "2026-12-01", "thoi_han_thang": 12, "tien_coc": 0}
    assert len(thieu("lập hợp đồng cho phòng 2", a, nay)) == 3
    assert thieu("hợp đồng P2 từ 1/12, 1 năm, không cọc", a, nay) == []
    assert thieu("làm hợp đồng ngày 1, 12 tháng, ko cọc", a, nay) == []
    assert thieu("hợp đồng P2 tháng 12, cọc 0", a, nay) == ["thời hạn thuê (mấy tháng)", "ngày bắt đầu"]
    b = {"ngay_bat_dau": "2026-12-02", "thoi_han_thang": 6, "tien_coc": 3_000_000}
    assert thieu("từ hôm nay, nửa năm, cọc 3tr", b, nay) == []
    assert thieu("từ hôm nay, sáu tháng, cọc 1 tháng", b, nay, gia_phong=3_000_000) == []
    assert thieu("từ hôm nay, 6 tháng, cọc 2 triệu", b, nay) == ["tiền cọc"]
    assert thieu("từ hôm nay, cọc 1 tháng", b, nay, gia_phong=2_500_000) == ["thời hạn thuê (mấy tháng)", "tiền cọc"]


def test_tro_ly_thieu_thong_tin_thi_khong_soan(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(
        goi_tool("soan_hop_dong", {"phong": "P1", "ngay_bat_dau": "2026-12-01", "thoi_han_thang": 12, "tien_coc": 0}),
        tra_loi("Anh cho em xin ngày bắt đầu, thời hạn và tiền cọc nhé."),
    )
    st, r = call(app, "POST", "/api/chat", {"text": "lập hợp đồng cho phòng 1 đi"}, tok)
    assert st == 200 and r["ban_nhap"] == []
    loi = json.dumps(bedrock.calls[-1], ensure_ascii=False)
    assert "CHƯA nói" in loi and "ngày bắt đầu" in loi and "tiền cọc" in loi


def test_tra_phong_dang_cho_thi_hop_dong_khong_lay_ten_nguoi_cu(svc):
    """Trả phòng còn chờ duyệt mà soạn hợp đồng: không được lấy tên người thuê cũ."""
    for h in svc.hoa_dons("ct1"):
        if h["phong"] == "P3" and h["tong"] > h["da_thu"]:
            svc.ghi_thu("ct1", h["ma_hd"], h["tong"] - h["da_thu"])
    svc.de_xuat_cap_nhat_phong("ct1", "P3", {"tra_phong": True})
    with pytest.raises(LoiNghiepVu, match="chưa có người thuê"):
        svc.noi_tiep("ct1", "de_xuat_hop_dong", "P3", "2026-12-05", 6, 3_000_000)
    # trả phòng + người mới cùng chờ → hợp đồng mang tên người MỚI, nối sau cả hai
    svc.de_xuat_cap_nhat_phong("ct1", "P3", {"ten_nguoi_thue": "Trần Thị Mới"})
    d = svc.noi_tiep("ct1", "de_xuat_hop_dong", "P3", "2026-12-05", 6, 3_000_000)
    assert d["payload"]["ten_nguoi_thue"] == "Trần Thị Mới" and len(d["phu_thuoc"]) == 2

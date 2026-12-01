"""Bản nháp nối tiếp (02/12): chủ trọ nhắn nhiều việc nối nhau một lần, duyệt bản cuối là duyệt luôn các bản trước.

Trước đây việc sau bị chặn vì việc trước còn chờ duyệt ("chỉ số đang chờ duyệt", "không có phòng P1", "còn nợ"...),
chủ trọ phải duyệt rồi nhắn lại.
"""

import pytest

from app.seed import dung_kich_ban
from app.service import LoiNghiepVu, Service
from app.store import MemoryStore
from tests.fakes import goi_tool, tra_loi
from tests.tro_giup import call, tai_khoan_thu


@pytest.fixture
def svc():
    s = Service(MemoryStore())
    dung_kich_ban(s, "c", "co_du_lieu")  # P2 nợ tháng 10; P3 đã trả đủ
    return s


def _moc(svc, ma):
    return svc.moc_truoc("c", svc.ky_hien_tai(), ma, "dien")


def test_A_chi_so_cho_duyet_roi_lap_hoa_don_mot_lan_bam(svc):
    ky = svc.ky_hien_tai()
    moi = _moc(svc, "P1") + 90
    cs = svc.noi_tiep("c", "de_xuat_chi_so", "P1", "dien", moi)
    hd = svc.noi_tiep("c", "de_xuat_lap_hoa_don", None, ["P1"])
    assert hd["phu_thuoc"] == [cs["id"]] and "Duyệt bản này sẽ duyệt luôn" in hd["mo_ta"]
    assert hd["payload"]["xem_truoc"][0]["tong"] > 0  # số tiền dự kiến tính theo chỉ số đang chờ
    kq = svc.duyet_nhap("c", hd["id"])  # MỘT lần bấm
    h = svc.hoa_don("c", ky, "P1")
    assert h is not None and svc.chi_so("c", ky, "P1", "dien") == moi
    assert kq["hoa_don"] == [h["ma_hd"]] and svc.nhaps("c") == []


def test_B_tao_nha_tro_roi_them_nguoi_thue():
    s = Service(MemoryStore())
    s.luu_profile("c", {"ten": "Nhà trọ mới"})  # có sẵn từ lúc đăng ký
    nha = s.de_xuat_tao_nha_tro("c", {"so_phong": 3, "gia_phong": 2_500_000, "don_gia_dien": 3500,
                                      "cach_tinh_nuoc": "theo_nguoi", "don_gia_nuoc": 100_000})
    ng = s.noi_tiep("c", "de_xuat_cap_nhat_phong", "P1", {"ten_nguoi_thue": "An", "so_nguoi": 2, "chi_so_dau_dien": 1200})
    assert ng["phu_thuoc"] == [nha["id"]]
    s.duyet_nhap("c", ng["id"])
    assert s.phong("c", "P1")["ten_nguoi_thue"] == "An" and len(s.phongs("c")) == 3


def test_E_them_nguoi_thue_roi_lam_hop_dong(svc):
    for h in svc.hoa_dons("c"):
        if h["phong"] == "P3" and h["tong"] > h["da_thu"]:
            svc.ghi_thu("c", h["ma_hd"], h["tong"] - h["da_thu"])
    svc.duyet_nhap("c", svc.de_xuat_cap_nhat_phong("c", "P3", {"tra_phong": True})["id"])
    ng = svc.noi_tiep("c", "de_xuat_cap_nhat_phong", "P3", {"ten_nguoi_thue": "Mai", "so_nguoi": 1})
    hd = svc.noi_tiep("c", "de_xuat_hop_dong", "P3", "2026-12-01", 12, 2_500_000)
    assert hd["phu_thuoc"] == [ng["id"]]
    svc.duyet_nhap("c", hd["id"])
    [h] = svc.hop_dongs("c")
    assert h["ten_nguoi_thue"] == "Mai" and svc.phong("c", "P3")["ten_nguoi_thue"] == "Mai"


def test_F_lap_hoa_don_roi_ghi_thu_dung_ma_hoa_don_that(svc):
    ky = svc.ky_hien_tai()
    svc.duyet_nhap("c", svc.de_xuat_chi_so("c", "P3", "dien", _moc(svc, "P3") + 50)["id"])
    lap = svc.noi_tiep("c", "de_xuat_lap_hoa_don", None, ["P3"])
    thu = svc.noi_tiep("c", "de_xuat_thu_tien", "P3", None, ky)
    assert thu["phu_thuoc"] == [lap["id"]]
    svc.duyet_nhap("c", thu["id"])
    h = svc.hoa_don("c", ky, "P3")
    assert h["trang_thai"] == "da_thu"  # mã hóa đơn trên bản sao khác mã thật: soạn lại khi duyệt nên vẫn đúng


def test_G_ghi_thu_roi_tra_phong(svc):
    thu = svc.noi_tiep("c", "de_xuat_thu_tien", "P2", None, None)
    tra = svc.noi_tiep("c", "de_xuat_cap_nhat_phong", "P2", {"tra_phong": True})
    assert tra["phu_thuoc"] == [thu["id"]]
    svc.duyet_nhap("c", tra["id"])
    assert svc.phong("c", "P2")["ten_nguoi_thue"] is None
    assert [h for h in svc.hoa_dons("c") if h["phong"] == "P2"] == []
    assert sum(x["so_tien"] for x in svc.so_thu("c") if x["phong"] == "P2" and x["nguon"] == "tro_ly") == 2_873_000


def test_chi_giu_ban_thuc_su_can(svc):
    """Bản nháp không liên quan (P5 trừ tiền) không bị kéo vào dây chuyền của P1."""
    khac = svc.de_xuat_dieu_chinh("c", "P5", "Sửa khóa", -50_000)
    cs = svc.noi_tiep("c", "de_xuat_chi_so", "P1", "dien", _moc(svc, "P1") + 90)
    hd = svc.noi_tiep("c", "de_xuat_lap_hoa_don", None, ["P1"])
    assert hd["phu_thuoc"] == [cs["id"]]
    svc.duyet_nhap("c", hd["id"])
    assert [n["id"] for n in svc.nhaps("c")] == [khac["id"]]


def test_bo_ban_truoc_thi_bo_ban_noi_tiep(svc):
    cs = svc.noi_tiep("c", "de_xuat_chi_so", "P1", "dien", _moc(svc, "P1") + 90)
    svc.noi_tiep("c", "de_xuat_lap_hoa_don", None, ["P1"])
    svc.huy_nhap("c", cs["id"])
    assert svc.nhaps("c") == []


def test_duyet_tung_ban_theo_thu_tu_van_duoc(svc):
    """Chủ trọ muốn xem kỹ: duyệt chỉ số trước, rồi duyệt hóa đơn (hoặc 'Duyệt tất cả' bấm lại bản đã duyệt kèm)."""
    cs = svc.noi_tiep("c", "de_xuat_chi_so", "P1", "dien", _moc(svc, "P1") + 90)
    hd = svc.noi_tiep("c", "de_xuat_lap_hoa_don", None, ["P1"])
    svc.duyet_nhap("c", cs["id"])
    svc.duyet_nhap("c", hd["id"])
    assert svc.hoa_don("c", svc.ky_hien_tai(), "P1")
    assert svc.duyet_nhap("c", cs["id"])["da_duyet_truoc"]


def test_khong_lam_duoc_ca_tren_ban_sao_thi_bao_loi_goc(svc):
    with pytest.raises(LoiNghiepVu, match="còn nợ"):
        svc.noi_tiep("c", "de_xuat_cap_nhat_phong", "P2", {"tra_phong": True})  # không có bản ghi thu nào đang chờ


def test_tro_ly_dien_roi_lap_hoa_don_trong_mot_tin(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    _, s = call(app, "GET", "/api/state", token=tok)
    p1 = next(p for p in s["phong"] if p["ma"] == "P1")
    moi = p1["chi_so_truoc"]["dien"] + 90
    bedrock.them(
        goi_tool("ghi_chi_so", {"phong": "P1", "loai": "dien", "gia_tri": moi}),
        goi_tool("lap_hoa_don", {"phong": ["P1"]}),
        tra_loi("Em đã soạn chỉ số và hóa đơn P1, anh duyệt bản hóa đơn là duyệt luôn chỉ số."),
    )
    st, r = call(app, "POST", "/api/chat", {"text": f"điện phòng 1 là {moi}, lập hóa đơn luôn"}, tok)
    assert st == 200 and [n["loai"] for n in r["ban_nhap"]] == ["ghi_chi_so", "lap_hoa_don"]
    hd = r["ban_nhap"][1]
    st, kq = call(app, "POST", f"/api/nhap/{hd['id']}/duyet", {}, tok)
    assert st == 200 and kq["hoa_don"]
    _, s = call(app, "GET", "/api/state", token=tok)
    assert s["ban_nhap"] == [] and any(h["phong"] == "P1" and h["ky"] == s["ky_hien_tai"] for h in s["hoa_don"])

"""Hóa đơn riêng một khoản: số tiền do chủ trọ nói, bản nháp chờ duyệt, không đè hóa đơn tháng, tiền về tự khớp."""

import pytest

from app import auth
from app.agent import so_tien_trong_cau
from app.seed import dung_kich_ban
from app.service import LoiNghiepVu, Service
from app.store import MemoryStore
from tests.fakes import goi_tool, tra_loi
from tests.tro_giup import call, duyet_het, tai_khoan_thu


@pytest.fixture
def svc():
    s = Service(MemoryStore())
    dung_kich_ban(s, "ct1", "co_du_lieu")
    return s


def _rieng(svc):
    return [h for h in svc.hoa_dons("ct1") if h.get("rieng")]


def test_lap_sau_khi_duyet_va_khong_de_hoa_don_thang(svc):
    ky = svc.ky_hien_tai()
    thang_truoc = {(h["ky"], h["phong"]): h["ma_hd"] for h in svc.hoa_dons("ct1")}
    d = svc.de_xuat_hoa_don_rieng("ct1", "P3", "Tiền cọc", 2_000_000)
    assert d["loai"] == "hoa_don_rieng" and "2.000.000đ" in d["mo_ta"]
    assert _rieng(svc) == []  # chưa duyệt thì chưa có
    kq = svc.duyet_nhap("ct1", d["id"])
    [hd] = _rieng(svc)
    assert kq["hoa_don"] == [hd["ma_hd"]]
    assert hd["tong"] == 2_000_000 and hd["phong"] == "P3" and hd["ky"] == ky and hd["trang_thai"] == "chua_thu"
    assert svc.hoa_don("ct1", ky, "P3") is None or not svc.hoa_don("ct1", ky, "P3").get("rieng")
    # hóa đơn tháng cũ vẫn nguyên
    for (k, p), ma in thang_truoc.items():
        assert svc.hoa_don("ct1", k, p)["ma_hd"] == ma


def test_lap_hoa_don_thang_sau_do_khong_dung_vao_hoa_don_rieng(svc):
    svc.duyet_nhap("ct1", svc.de_xuat_hoa_don_rieng("ct1", "P2", "Phí sửa khóa", 150_000)["id"])
    ma = "P2"
    moc = svc.moc_truoc("ct1", svc.ky_hien_tai(), ma, "dien")
    svc.duyet_nhap("ct1", svc.de_xuat_chi_so("ct1", ma, "dien", moc + 50)["id"])
    svc.duyet_nhap("ct1", svc.de_xuat_lap_hoa_don("ct1", phongs=[ma])["id"])
    thang = svc.hoa_don("ct1", svc.ky_hien_tai(), ma)
    [rieng] = _rieng(svc)
    assert not thang.get("rieng") and thang["ma_hd"] != rieng["ma_hd"] and rieng["tong"] == 150_000


def test_tien_ve_tu_khop_va_link_nguoi_thue(svc):
    svc.duyet_nhap("ct1", svc.de_xuat_hoa_don_rieng("ct1", "P1", "Thử chuyển khoản", 10_000)["id"])
    [hd] = _rieng(svc)
    gd = svc.xu_ly_giao_dich("ct1", {"id": "gialap-9", "nguon": "gia_lap", "so_tien": 10_000, "thoi_gian": "",
                                      "noi_dung": f"{hd['ma_hd']} chuyen tien", "so_tk": "1"})
    assert gd["trang_thai"] == "da_khop"
    [hd] = _rieng(svc)
    assert hd["trang_thai"] == "da_thu"
    ct, theo_link = svc.tra_hoa_don_theo_token(hd["token"])
    assert ct == "ct1" and theo_link["ma_hd"] == hd["ma_hd"] and theo_link.get("rieng")


@pytest.mark.parametrize("so_tien,mo_ta", [(500, "x"), (2_000_000, "  ")])
def test_tu_choi_so_tien_hoac_ly_do_khong_hop_le(svc, so_tien, mo_ta):
    with pytest.raises(LoiNghiepVu):
        svc.de_xuat_hoa_don_rieng("ct1", "P1", mo_ta, so_tien)


@pytest.mark.parametrize("cau,ra", [
    ("tạo 1 hóa đơn 10k cho phòng 1", {10_000}),
    ("thu tiền cọc phòng 3 2tr5", {2_500_000}),
    ("hóa đơn 2 triệu cho p3", {2_000_000}),
    ("phí sửa khóa 1.500.000đ phòng 2", {1_500_000}),
    ("tạo hóa đơn tiền cọc hai triệu", set()),
])
def test_doc_so_tien_trong_cau(cau, ra):
    assert so_tien_trong_cau(cau) == ra


def test_tro_ly_tao_hoa_don_rieng_va_chan_so_tu_nghi_ra(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(
        goi_tool("tao_hoa_don_rieng", {"phong": "P1", "so_tien": 100000, "mo_ta": "Thử chuyển khoản"}),  # sai số
        goi_tool("tao_hoa_don_rieng", {"phong": "P1", "so_tien": 10000, "mo_ta": "Thử chuyển khoản"}),
        tra_loi("Em đã soạn hóa đơn riêng 10.000đ cho P1, anh bấm Duyệt nhé."),
    )
    st, r = call(app, "POST", "/api/chat", {"text": "tạo 1 hóa đơn 10k cho phòng 1"}, tok)
    assert st == 200, r
    assert [n["loai"] for n in r["ban_nhap"]] == ["hoa_don_rieng"] and r["ban_nhap"][0]["payload"]["so_tien"] == 10000
    loi = bedrock.calls[1]["messages"][-1]["content"][0]["toolResult"]
    assert loi["status"] == "error" and "không khớp" in str(loi)
    duyet_het(app, tok)
    _, s = call(app, "GET", "/api/state", token=tok)
    rieng = [h for h in s["hoa_don"] if h.get("rieng")]
    assert len(rieng) == 1 and rieng[0]["tong"] == 10000
    # trang người thuê mở được, có tên khoản
    ct = auth.doc_token(tok)
    hd = app.svc.tra_hoa_don_theo_ma(rieng[0]["ma_hd"])[1]
    st, pub = call(app, "GET", "/api/public/hoa-don", q={"t": hd["token"]})
    assert st == 200 and pub["hoa_don"]["rieng"] and pub["hoa_don"]["mo_ta"] == "Thử chuyển khoản" and ct


def test_tro_ly_chan_so_tien_khi_chu_tro_chua_noi_so_nao(ctx):
    # Lỗi tìm thấy khi kiểm thử 02/12: câu không có số tiền thì bước đối chiếu bị bỏ qua, số AI tự nghĩ ra thành bản nháp
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(
        goi_tool("tao_hoa_don_rieng", {"phong": "P3", "so_tien": 2_000_000, "mo_ta": "Tiền cọc"}),
        tra_loi("Anh/chị muốn thu tiền cọc bao nhiêu ạ?"),
    )
    st, r = call(app, "POST", "/api/chat", {"text": "tạo hóa đơn tiền cọc cho phòng 3"}, tok)
    assert st == 200, r
    assert r["ban_nhap"] == []
    loi = bedrock.calls[1]["messages"][-1]["content"][0]["toolResult"]
    assert loi["status"] == "error" and "chưa nói số tiền" in str(loi)


def test_tro_ly_nhan_so_tien_chu_tro_noi_o_luot_truoc(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(tra_loi("Hóa đơn 2.000.000đ cho P3 là thu khoản gì ạ?"))
    st, r = call(app, "POST", "/api/chat", {"text": "tạo hóa đơn 2tr cho phòng 3"}, tok)
    assert st == 200, r
    bedrock.them(
        goi_tool("tao_hoa_don_rieng", {"phong": "P3", "so_tien": 2_000_000, "mo_ta": "Tiền cọc"}),
        tra_loi("Em đã soạn hóa đơn riêng tiền cọc 2.000.000đ cho P3."),
    )
    st, r = call(app, "POST", "/api/chat", {"text": "tiền cọc", "phien": r["phien"]}, tok)
    assert st == 200, r
    assert [n["payload"]["so_tien"] for n in r["ban_nhap"]] == [2_000_000]

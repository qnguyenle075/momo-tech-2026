"""Thiết lập nhà trọ thật: tài khoản ngân hàng nhận tiền, chỉ số đầu của phòng."""

import pytest

from app.ngan_hang import tim_ngan_hang
from app.service import LoiNghiepVu
from tests.fakes import goi_tool, tra_loi
from tests.tro_giup import call, duyet_het, tai_khoan_thu


def _dang_ky(app, ten="chutro_tl"):
    _, d = call(app, "POST", "/api/dang-ky", {"ten_dang_nhap": ten, "mat_khau": "matkhau123"})
    return d["token"], d["ct"]


def _nha_tro_2_phong(app, ct):
    app.svc.de_xuat_tao_nha_tro(ct, {"so_phong": 2, "gia_phong": 2_000_000, "don_gia_dien": 3_500,
                                     "cach_tinh_nuoc": "theo_nguoi", "don_gia_nuoc": 100_000})
    for n in app.svc.nhaps(ct):
        app.svc.duyet_nhap(ct, n["id"])


# ---------- ngân hàng ----------

@pytest.mark.parametrize("ten,bin_", [("MB", "970422"), ("mb bank", "970422"), ("Ngân hàng Quân Đội", "970422"),
                                      ("Vietcombank", "970436"), ("vcb", "970436"), ("techcombank", "970407"),
                                      ("BIDV", "970418"), ("Viettinbank", "970415")])
def test_tim_ngan_hang(ten, bin_):
    assert tim_ngan_hang(ten)[0] == bin_


def test_tim_ngan_hang_khong_co():
    assert tim_ngan_hang("Ngân hàng Sao Hỏa") is None


def test_ai_cai_ngan_hang_qua_ban_nhap(ctx):
    app, _ = ctx
    tok, ct = _dang_ky(app)
    d = app.svc.de_xuat_ngan_hang(ct, "mb", "0123 456 789", "Nguyễn Văn A")
    assert d["loai"] == "ngan_hang" and "MB Bank" in d["mo_ta"] and "0123456789" in d["mo_ta"]
    assert app.svc.profile(ct)["ngan_hang"] is None  # chưa duyệt thì chưa cài
    duyet_het(app, tok)
    nh = app.svc.profile(ct)["ngan_hang"]
    assert nh == {"bin": "970422", "ten_ngan_hang": "MB Bank", "so_tk": "0123456789", "ten_tk": "NGUYEN VAN A"}
    assert app.store.get("ACCT#0123456789", "-") == {"ct": ct}


def test_doi_ngan_hang_bo_lien_ket_cu(ctx):
    app, _ = ctx
    tok, ct = _dang_ky(app)
    body = {"bin": "970422", "ten_ngan_hang": "MB Bank", "so_tk": "111111", "ten_tk": "A"}
    assert call(app, "POST", "/api/ngan-hang", body, tok)[0] == 200
    assert call(app, "POST", "/api/ngan-hang", {**body, "so_tk": "222222"}, tok)[0] == 200
    assert app.store.get("ACCT#111111", "-") is None
    assert app.store.get("ACCT#222222", "-") == {"ct": ct}


def test_ngan_hang_la_va_thu_nghiem(ctx):
    app, _ = ctx
    _, ct = _dang_ky(app)
    with pytest.raises(LoiNghiepVu, match="Chưa hỗ trợ ngân hàng"):
        app.svc.de_xuat_ngan_hang(ct, "Ngân hàng Sao Hỏa", "123", "A")
    with pytest.raises(LoiNghiepVu, match="Số tài khoản"):
        app.svc.de_xuat_ngan_hang(ct, "mb", "abc", "A")
    tok = tai_khoan_thu(app)
    st, d = call(app, "POST", "/api/ngan-hang", {"bin": "970422", "so_tk": "1", "ten_tk": "A"}, tok)
    assert st == 400 and "ngân hàng giả" in d["loi"]


def test_state_co_danh_sach_ngan_hang(ctx):
    app, _ = ctx
    tok, _ = _dang_ky(app)
    _, s = call(app, "GET", "/api/state", token=tok)
    assert {"bin": "970436", "ten": "Vietcombank"} in s["ds_ngan_hang"]


def test_chat_cai_ngan_hang(ctx):
    app, bedrock = ctx
    tok, ct = _dang_ky(app)
    bedrock.them(goi_tool("cai_tai_khoan_ngan_hang", {"ngan_hang": "Vietcombank", "so_tk": "9988776655",
                                                      "ten_tk": "Tran Thi B"}),
                 tra_loi("Em đã tạo bản nháp, anh/chị bấm Duyệt nhé."))
    st, r = call(app, "POST", "/api/chat", {"text": "tài khoản nhận tiền vietcombank 9988776655 tran thi b"}, tok)
    assert st == 200 and r["tool"] == ["cai_tai_khoan_ngan_hang"] and len(r["ban_nhap"]) == 1
    assert "Tài khoản nhận tiền: chưa cài" in bedrock.calls[0]["system"][0]["text"]


# ---------- chỉ số đầu ----------

def test_phong_moi_chua_co_chi_so_dau_thi_chua_ghi(ctx):
    app, _ = ctx
    _, ct = _dang_ky(app)
    _nha_tro_2_phong(app, ct)
    with pytest.raises(LoiNghiepVu, match="chưa có chỉ số điện đầu"):
        app.svc.de_xuat_chi_so(ct, "P1", "dien", 12_268)


def test_co_chi_so_dau_thi_tinh_dung_tien_dien(ctx):
    app, _ = ctx
    tok, ct = _dang_ky(app)
    _nha_tro_2_phong(app, ct)
    d = app.svc.de_xuat_cap_nhat_phong(ct, "P1", {"chi_so_dau_dien": 12_180, "ten_nguoi_thue": "Lê Văn C"})
    assert "chỉ số điện đầu 12180" in d["mo_ta"]
    duyet_het(app, tok)
    app.svc.de_xuat_chi_so(ct, "P1", "dien", 12_268)
    duyet_het(app, tok)
    app.svc.de_xuat_lap_hoa_don(ct)
    duyet_het(app, tok)
    hd = next(h for h in app.svc.hoa_dons(ct) if h["phong"] == "P1")
    assert hd["tong"] == 2_000_000 + 88 * 3_500 + 100_000


def test_chi_so_dau_khong_am(ctx):
    app, _ = ctx
    _, ct = _dang_ky(app)
    _nha_tro_2_phong(app, ct)
    with pytest.raises(LoiNghiepVu, match="không được âm"):
        app.svc.de_xuat_cap_nhat_phong(ct, "P1", {"chi_so_dau_dien": -5})


def test_phong_co_chi_so_ky_truoc_khong_can_chi_so_dau(ctx):
    app, _ = ctx
    tok = tai_khoan_thu(app)  # kịch bản co_du_lieu: phòng đã có chỉ số 2 kỳ trước
    _, s = call(app, "GET", "/api/state", token=tok)
    assert s["phong"][1]["chi_so_truoc"]["dien"] > 0


@pytest.mark.parametrize("ten", ["cai_tai_khoan_ngan_hang", "chi_so_dau_dien"])
def test_khong_lo_ten_tool_moi(ctx, ten):
    app, bedrock = ctx
    tok, _ = _dang_ky(app)
    bedrock.them(tra_loi(f"Anh/chị cho em số tài khoản để em dùng {ten} nhé."))
    _, r = call(app, "POST", "/api/chat", {"text": "cài ngân hàng giúp tôi"}, tok)
    assert ten not in r["tra_loi"]

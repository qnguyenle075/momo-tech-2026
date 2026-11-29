"""Đăng nhập, đăng ký, phiên của nhà trọ demo cũ."""

import pytest

from app import auth
from app.service import LoiNghiepVu
from tests.tro_giup import call, tai_khoan_thu


def test_can_dang_nhap(ctx):
    app, _ = ctx
    assert call(app, "GET", "/api/state")[0] == 401
    assert call(app, "GET", "/api/state", token="x.y.z")[0] == 401


def test_dang_ky_dang_nhap(ctx):
    app, _ = ctx
    st, _ = call(app, "POST", "/api/dang-ky", {"ten_dang_nhap": "chutro1", "mat_khau": "matkhau123"})
    assert st == 200
    assert call(app, "POST", "/api/dang-ky", {"ten_dang_nhap": "chutro1", "mat_khau": "matkhau123"})[0] == 400
    assert call(app, "POST", "/api/dang-nhap", {"ten_dang_nhap": "chutro1", "mat_khau": "sai-roi-nhe"})[0] == 401
    st, d = call(app, "POST", "/api/dang-nhap", {"ten_dang_nhap": "CHUTRO1", "mat_khau": "matkhau123"})
    assert st == 200 and d["token"]


def test_service_tao_tai_khoan(ctx):
    app, _ = ctx
    ct = app.svc.tao_tai_khoan(" ChuTro9 ", "matkhau123", "Nhà A")
    assert app.svc.tai_khoan("chutro9")["ct"] == ct
    assert app.svc.profile(ct)["ten"] == "Nhà A" and "demo" not in app.svc.profile(ct)
    with pytest.raises(LoiNghiepVu, match="đã có người dùng"):
        app.svc.tao_tai_khoan("chutro9", "matkhau123", "x")
    with pytest.raises(LoiNghiepVu, match="3–30 ký tự"):
        app.svc.tao_tai_khoan("ab", "matkhau123", "x")
    with pytest.raises(LoiNghiepVu, match="3–30 ký tự"):
        app.svc.tao_tai_khoan("chutro10", "ngan", "x")
    assert app.svc.tai_khoan("khongco") is None


def test_khong_con_demo_start(ctx):
    app, _ = ctx
    assert call(app, "POST", "/api/demo/start")[0] == 404


def test_phien_demo_cu_van_mo_nhung_khong_gia_lap(ctx):
    app, _ = ctx
    app.svc.luu_profile("ctcu", {"ct": "ctcu", "ten": "Nhà trọ Demo Hoa Mai", "demo": True,
                                 "ngan_hang": None, "bang_gia": None})
    tok = auth.tao_token("ctcu")
    st, s = call(app, "GET", "/api/state", token=tok)
    assert st == 200 and s["nha_tro"]["thu_nghiem"] is False and "demo" not in s["nha_tro"]
    assert call(app, "POST", "/api/gia-lap/tien-ve", {"kieu": "dung_ma"}, tok)[0] == 403


def test_tai_khoan_thu_nghiem_khong_doi_ngan_hang(ctx):
    app, _ = ctx
    st, d = call(app, "POST", "/api/ngan-hang",
                 {"bin": "970422", "so_tk": "123456", "ten_tk": "A"}, tai_khoan_thu(app))
    assert st == 400 and "ngân hàng giả" in d["loi"]

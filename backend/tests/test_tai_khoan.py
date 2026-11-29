"""Dữ liệu demo, đăng nhập, đăng ký."""

from tests.tro_giup import call, demo


def test_demo_co_du_lieu(ctx):
    app, _ = ctx
    tok = demo(app)
    st, s = call(app, "GET", "/api/state", token=tok)
    assert st == 200
    assert len(s["phong"]) == 6
    assert len(s["hoa_don"]) == 12  # 6 phòng × 2 kỳ trước
    no = {h["phong"] for h in s["hoa_don"] if h["trang_thai"] != "da_thu"}
    assert no == {"P2", "P5"}
    assert all(p["chi_so"]["dien"] is None for p in s["phong"])  # kỳ hiện tại chưa có chỉ số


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

"""Đổi mật khẩu, mã khôi phục, quên mật khẩu. Không qua AI."""

from tests.tro_giup import call


def dang_ky(app, ten="chutro1", mk="matkhau123"):
    st, d = call(app, "POST", "/api/dang-ky", {"ten_dang_nhap": ten, "mat_khau": mk, "ten_nha_tro": "Trọ A"})
    assert st == 200, d
    return d


def test_dang_ky_cap_ma_khoi_phuc_va_quen_mat_khau(ctx):
    app, _ = ctx
    d = dang_ky(app)
    ma = d["ma_khoi_phuc"]
    assert len(ma) == 14 and ma.count("-") == 2
    _, s = call(app, "GET", "/api/state", token=d["token"])
    assert s["nha_tro"]["ten_dang_nhap"] == "chutro1"
    # gõ thường, có khoảng trắng vẫn nhận
    st, r = call(app, "POST", "/api/quen-mat-khau",
                 {"ten_dang_nhap": "ChuTro1", "ma_khoi_phuc": ma.lower().replace("-", " "), "mat_khau_moi": "moi12345"})
    assert st == 200, r and r["ma_khoi_phuc"] != ma
    assert call(app, "GET", "/api/state", token=r["token"])[0] == 200
    assert call(app, "GET", "/api/state", token=d["token"])[0] == 401  # phiên cũ hết hiệu lực
    assert call(app, "POST", "/api/dang-nhap", {"ten_dang_nhap": "chutro1", "mat_khau": "matkhau123"})[0] == 401
    assert call(app, "POST", "/api/dang-nhap", {"ten_dang_nhap": "chutro1", "mat_khau": "moi12345"})[0] == 200
    # mã đã dùng thì hết hiệu lực
    st, r2 = call(app, "POST", "/api/quen-mat-khau", {"ten_dang_nhap": "chutro1", "ma_khoi_phuc": ma, "mat_khau_moi": "khac12345"})
    assert st == 400 and "không đúng" in r2["loi"]


def test_sai_ma_5_lan_thi_khoa(ctx):
    app, _ = ctx
    ma = dang_ky(app)["ma_khoi_phuc"]
    for _ in range(5):
        st, r = call(app, "POST", "/api/quen-mat-khau", {"ten_dang_nhap": "chutro1", "ma_khoi_phuc": "AAAA-BBBB-CCCC", "mat_khau_moi": "moi12345"})
        assert st == 400
    st, r = call(app, "POST", "/api/quen-mat-khau", {"ten_dang_nhap": "chutro1", "ma_khoi_phuc": ma, "mat_khau_moi": "moi12345"})
    assert st == 400 and "quá nhiều lần" in r["loi"]  # khóa cả khi đúng mã


def test_doi_mat_khau(ctx):
    app, _ = ctx
    d = dang_ky(app)
    tok = d["token"]
    st, r = call(app, "POST", "/api/doi-mat-khau", {"ten_dang_nhap": "chutro1", "mat_khau_cu": "sai", "mat_khau_moi": "moi12345"}, tok)
    assert st == 400 and "hiện tại không đúng" in r["loi"]
    st, r = call(app, "POST", "/api/doi-mat-khau", {"ten_dang_nhap": "chutro1", "mat_khau_cu": "matkhau123", "mat_khau_moi": "ngan"}, tok)
    assert st == 400
    st, r = call(app, "POST", "/api/doi-mat-khau", {"ten_dang_nhap": "chutro1", "mat_khau_cu": "matkhau123", "mat_khau_moi": "moi12345"}, tok)
    assert st == 200, r
    assert call(app, "GET", "/api/state", token=r["token"])[0] == 200  # máy đang dùng vẫn đăng nhập
    assert call(app, "GET", "/api/state", token=tok)[0] == 401          # máy khác (token cũ) phải đăng nhập lại
    assert call(app, "POST", "/api/dang-nhap", {"ten_dang_nhap": "chutro1", "mat_khau": "moi12345"})[0] == 200
    # mã khôi phục mới phải nhập đúng mật khẩu hiện tại
    st, r2 = call(app, "POST", "/api/ma-khoi-phuc", {"ten_dang_nhap": "chutro1", "mat_khau": "moi12345"}, r["token"])
    assert st == 200 and r2["ma_khoi_phuc"] != d["ma_khoi_phuc"]


def test_khong_doi_mat_khau_tai_khoan_nguoi_khac(ctx):
    app, _ = ctx
    a = dang_ky(app, "chutro_a")
    dang_ky(app, "chutro_b")
    st, r = call(app, "POST", "/api/doi-mat-khau", {"ten_dang_nhap": "chutro_b", "mat_khau_cu": "matkhau123", "mat_khau_moi": "moi12345"}, a["token"])
    assert st == 400 and "không đúng với tài khoản" in r["loi"]


def test_tai_khoan_thu_nghiem_khong_doi_mat_khau(ctx):
    """Tài khoản giám khảo dùng chung: một người đổi mật khẩu là cả nhóm bị khóa ngoài."""
    from app.seed import tao_tai_khoan_thu

    app, _ = ctx
    r = tao_tai_khoan_thu(app.svc, "giamkhao9", "day_du")
    tok = call(app, "POST", "/api/dang-nhap", {"ten_dang_nhap": "giamkhao9", "mat_khau": r["mat_khau"]})[1]["token"]
    st, d = call(app, "POST", "/api/doi-mat-khau", {"ten_dang_nhap": "giamkhao9", "mat_khau_cu": r["mat_khau"], "mat_khau_moi": "moi12345"}, tok)
    assert st == 400 and "thử nghiệm" in d["loi"]
    app.svc.tao_ma_khoi_phuc("giamkhao9")  # kể cả khi có mã (đội tạo nhầm) cũng không đặt lại được
    st, d = call(app, "POST", "/api/quen-mat-khau", {"ten_dang_nhap": "giamkhao9", "ma_khoi_phuc": "x", "mat_khau_moi": "moi12345"})
    assert st == 400 and "thử nghiệm" in d["loi"]


def test_script_doi_dat_lai_mat_khau(capsys):
    import sys

    sys.path.insert(0, "scripts")
    import dat_lai_mat_khau
    from app import auth
    from app.service import Service
    from app.store import MemoryStore

    store = MemoryStore()
    Service(store).tao_tai_khoan("chutro1", "matkhau123", "Trọ A")
    assert dat_lai_mat_khau.main(["--ten", "chutro1"], store=store) == 0
    out = capsys.readouterr().out
    mk = out.split("Mật khẩu tạm: ")[1].split()[0]
    assert auth.kiem_tra_mat_khau(mk, Service(store).tai_khoan("chutro1")["mk"])
    assert dat_lai_mat_khau.main(["--ten", "khongco"], store=store) == 1

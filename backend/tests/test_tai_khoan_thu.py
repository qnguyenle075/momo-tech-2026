"""Tài khoản thử nghiệm: kịch bản dữ liệu, tạo mới, làm mới tại chỗ."""

import pytest

from app.seed import tao_mat_khau, tao_tai_khoan_thu, xoa_du_lieu_nha_tro
from app.service import LoiNghiepVu
from app.store import MemoryStore
from tests.tro_giup import call


def dang_nhap(app, ten, mk):
    st, d = call(app, "POST", "/api/dang-nhap", {"ten_dang_nhap": ten, "mat_khau": mk})
    assert st == 200, d
    return d["token"]


def test_tao_moi_co_du_lieu(ctx):
    app, _ = ctx
    r = tao_tai_khoan_thu(app.svc, "giamkhao1", "co_du_lieu")
    assert r["lam_moi"] is False and len(r["mat_khau"]) >= 8
    tok = dang_nhap(app, "giamkhao1", r["mat_khau"])
    _, s = call(app, "GET", "/api/state", token=tok)
    assert len(s["phong"]) == 6 and len(s["hoa_don"]) == 12
    assert s["nha_tro"]["thu_nghiem"] is True and s["nha_tro"]["kich_ban"] == "co_du_lieu"
    assert {h["phong"] for h in s["hoa_don"] if h["trang_thai"] != "da_thu"} == {"P2", "P5"}
    assert all(p["chi_so"]["dien"] is None for p in s["phong"])  # kỳ hiện tại chưa có chỉ số


def test_tao_moi_trong(ctx):
    app, _ = ctx
    r = tao_tai_khoan_thu(app.svc, "thu_trong", "trong")
    p = app.svc.profile(r["ct"])
    assert p["thu_nghiem"] and p["kich_ban"] == "trong" and p["bang_gia"] is None
    assert app.svc.phongs(r["ct"]) == []


def test_lam_moi_giu_ct_va_phien(ctx):
    app, _ = ctx
    r = tao_tai_khoan_thu(app.svc, "giamkhao2", "co_du_lieu")
    tok = dang_nhap(app, "giamkhao2", r["mat_khau"])
    link_cu = app.svc.hoa_dons(r["ct"])[0]["token"]
    assert call(app, "GET", "/api/public/hoa-don", q={"t": link_cu})[0] == 200
    r2 = tao_tai_khoan_thu(app.svc, "giamkhao2", "trong")
    assert r2 == {"ct": r["ct"], "ten_dang_nhap": "giamkhao2", "mat_khau": None, "lam_moi": True}
    _, s = call(app, "GET", "/api/state", token=tok)  # phiên cũ vẫn dùng được
    assert s["phong"] == [] and s["hoa_don"] == [] and s["giao_dich"] == []
    assert s["nha_tro"]["kich_ban"] == "trong"
    assert call(app, "GET", "/api/public/hoa-don", q={"t": link_cu})[0] == 404
    assert dang_nhap(app, "giamkhao2", r["mat_khau"])  # mật khẩu giữ nguyên


def test_khong_lam_moi_tai_khoan_that(ctx):
    app, _ = ctx
    ct = app.svc.tao_tai_khoan("chutro_that", "matkhau123", "Nhà thật")
    app.svc.luu_phong(ct, {"ma": "P1", "so_nguoi": 1})
    with pytest.raises(LoiNghiepVu, match="không phải tài khoản thử nghiệm"):
        tao_tai_khoan_thu(app.svc, "chutro_that", "trong")
    assert len(app.svc.phongs(ct)) == 1


def test_kich_ban_la_khong_tao_gi(ctx):
    app, _ = ctx
    with pytest.raises(LoiNghiepVu, match="Kịch bản không hợp lệ"):
        tao_tai_khoan_thu(app.svc, "giamkhao3", "lon_xon")
    assert app.svc.tai_khoan("giamkhao3") is None


def test_ten_khong_hop_le(ctx):
    app, _ = ctx
    with pytest.raises(LoiNghiepVu, match="3–30 ký tự"):
        tao_tai_khoan_thu(app.svc, "Giám khảo", "trong")


def test_store_keys_gom_ca_bo_dem():
    s = MemoryStore()
    s.put("CT#a", "PROFILE", {})
    s.incr("CT#a", "QUOTA#2026-11-29", {"calls": 1})
    assert sorted(s.keys("CT#a")) == ["PROFILE", "QUOTA#2026-11-29"]
    s.delete("CT#a", "QUOTA#2026-11-29")
    assert s.keys("CT#a") == ["PROFILE"]


def test_lam_moi_cung_kich_ban_xoa_link_hoa_don_cu(ctx):
    app, _ = ctx
    r = tao_tai_khoan_thu(app.svc, "giamkhao4", "co_du_lieu")
    hd_cu = app.svc.hoa_dons(r["ct"])[0]
    tao_tai_khoan_thu(app.svc, "giamkhao4", "co_du_lieu")  # các hóa đơn (ct, kỳ, phòng) được tạo lại
    assert call(app, "GET", "/api/public/hoa-don", q={"t": hd_cu["token"]})[0] == 404
    assert app.svc.tra_hoa_don_theo_ma(hd_cu["ma_hd"]) is None


def test_lam_moi_bi_ngat_van_chay_lai_duoc(ctx):
    app, _ = ctx
    r = tao_tai_khoan_thu(app.svc, "giamkhao5", "co_du_lieu")
    xoa_du_lieu_nha_tro(app.svc, r["ct"])  # giả sử script dừng ngay sau bước xóa
    assert tao_tai_khoan_thu(app.svc, "giamkhao5", "co_du_lieu")["lam_moi"] is True
    assert len(app.svc.phongs(r["ct"])) == 6


def test_mat_khau_de_go_tay():
    import re
    for _ in range(50):
        mk = tao_mat_khau()
        assert len(mk) == 12 and re.fullmatch(r"[abcdefghjkmnpqrstuvwxyz23456789]+", mk)


def test_tao_moi_loi_giua_chung_thi_tra_lai_ten(ctx, monkeypatch):
    from app import seed

    app, _ = ctx

    def hong(svc, ct):
        svc.luu_phong(ct, {"ma": "P1", "so_nguoi": 1})
        raise RuntimeError("DynamoDB throttled")

    monkeypatch.setitem(seed.KICH_BAN, "co_du_lieu", hong)
    with pytest.raises(RuntimeError):
        tao_tai_khoan_thu(app.svc, "giamkhao6", "co_du_lieu")
    assert app.svc.tai_khoan("giamkhao6") is None  # tên được trả lại, chạy lại là tạo mới
    monkeypatch.undo()
    assert tao_tai_khoan_thu(app.svc, "giamkhao6", "co_du_lieu")["mat_khau"]

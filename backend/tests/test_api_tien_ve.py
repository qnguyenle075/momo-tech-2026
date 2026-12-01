"""API tiền về: webhook SePay, giả lập, khớp tay, trang người thuê."""

from app import auth, config
from tests.tro_giup import call, tai_khoan_thu, duyet_het


def test_sepay_webhook(ctx, monkeypatch):
    app, _ = ctx
    monkeypatch.setattr(config, "SEPAY_API_KEY", "k3y")
    _, d = call(app, "POST", "/api/dang-ky", {"ten_dang_nhap": "chutro3", "mat_khau": "matkhau123"})
    tok = d["token"]
    call(app, "POST", "/api/ngan-hang", {"bin": "970422", "so_tk": "0123 456 789", "ten_tk": "nguyen van a"}, tok)
    body = {"id": 1, "gateway": "MBBank", "transactionDate": "2026-11-28 10:00:00", "accountNumber": "0123456789",
            "content": "abc", "transferType": "in", "transferAmount": 100000, "referenceCode": "FT1"}
    assert call(app, "POST", "/webhooks/sepay", body, headers={"Authorization": "Apikey sai"})[0] == 401
    st, r = call(app, "POST", "/webhooks/sepay", body, headers={"Authorization": "Apikey k3y"})
    assert st == 200 and r["success"] is True
    _, s = call(app, "GET", "/api/state", token=tok)
    assert len(s["giao_dich"]) == 1 and s["giao_dich"][0]["trang_thai"] == "chua_khop"
    # gửi trùng (SePay retry) → không ghi hai lần
    call(app, "POST", "/webhooks/sepay", body, headers={"Authorization": "Apikey k3y"})
    _, s = call(app, "GET", "/api/state", token=tok)
    assert len(s["giao_dich"]) == 1


def test_sepay_phan_hoi_dung_y_nguyen_success_true(ctx, monkeypatch):
    """SePay chỉ coi là thành công khi body đúng {"success": true}; payload "Gửi thử" (tài khoản mẫu, id 0) cũng vậy."""
    app, _ = ctx
    monkeypatch.setattr(config, "SEPAY_API_KEY", "k3y")
    gui_thu = {"id": 0, "gateway": "Vietcombank", "transactionDate": "2024-07-02 11:08:33", "accountNumber": "1017588888",
               "subAccount": "", "code": None, "content": "SEVN63DC8E5C chuyen tien", "transferType": "in",
               "description": "", "transferAmount": 5000000, "accumulated": 0, "referenceCode": "FT24012345678"}
    st, r = call(app, "POST", "/webhooks/sepay", gui_thu, headers={"Authorization": "Apikey k3y"})
    assert st == 200 and r == {"success": True}
    st, r = call(app, "POST", "/webhooks/sepay", {**gui_thu, "transferType": "out"}, headers={"Authorization": "Apikey k3y"})
    assert st == 200 and r == {"success": True}


def test_sepay_chua_cau_hinh_key(ctx, monkeypatch):
    app, _ = ctx
    monkeypatch.setattr(config, "SEPAY_API_KEY", "")
    assert call(app, "POST", "/webhooks/sepay", {"id": 1}, headers={"Authorization": "Apikey "})[0] == 503


def test_gia_lap_chi_cho_tai_khoan_thu_nghiem(ctx):
    app, _ = ctx
    _, d = call(app, "POST", "/api/dang-ky", {"ten_dang_nhap": "chutro4", "mat_khau": "matkhau123"})
    assert call(app, "POST", "/api/gia-lap/tien-ve", {"kieu": "dung_ma"}, d["token"])[0] == 403


def _lap_hoa_don_ky_nay_cho_p2(app, tok):
    svc, ct = app.svc, auth.doc_token(tok)
    ky = svc.ky_hien_tai()
    svc.de_xuat_chi_so(ct, "P2", "dien", svc.chi_so_truoc(ct, ky, "P2", "dien") + 80)
    duyet_het(app, tok)
    svc.de_xuat_lap_hoa_don(ct)
    duyet_het(app, tok)


def test_gia_lap_tra_gop(ctx):
    app, _ = ctx
    tok = tai_khoan_thu(app)
    _lap_hoa_don_ky_nay_cho_p2(app, tok)
    st, r = call(app, "POST", "/api/gia-lap/tien-ve", {"kieu": "gop", "phong": "P2"}, tok)
    assert st == 200, r
    assert r["giao_dich"]["trang_thai"] == "da_khop" and len(r["giao_dich"]["phan_bo"]) == 2
    _, s = call(app, "GET", "/api/state", token=tok)
    assert all(h["trang_thai"] == "da_thu" for h in s["hoa_don"] if h["phong"] == "P2")


def test_gia_lap_tra_gop_khong_co_phong_no_2_ky(ctx):
    app, _ = ctx
    st, r = call(app, "POST", "/api/gia-lap/tien-ve", {"kieu": "gop"}, tai_khoan_thu(app))
    assert st == 400 and "2 kỳ" in r["loi"]


def test_gia_lap_kieu_la(ctx):
    app, _ = ctx
    assert call(app, "POST", "/api/gia-lap/tien-ve", {"kieu": "lon_xon"}, tai_khoan_thu(app))[0] == 400


def test_bo_qua_giao_dich(ctx):
    app, _ = ctx
    tok = tai_khoan_thu(app)
    _, r = call(app, "POST", "/api/gia-lap/tien-ve", {"kieu": "khong_ma"}, tok)
    gd_id = r["giao_dich"]["id"]
    st, r = call(app, "POST", f"/api/giao-dich/{gd_id}/bo-qua", {}, tok)
    assert st == 200 and r["giao_dich"]["trang_thai"] == "bo_qua"
    _, s = call(app, "GET", "/api/state", token=tok)
    assert next(g for g in s["giao_dich"] if g["id"] == gd_id)["trang_thai"] == "bo_qua"
    ma = next(h["ma_hd"] for h in s["hoa_don"] if h["tong"] > h["da_thu"])
    assert call(app, "POST", f"/api/giao-dich/{gd_id}/khop", {"ma_hd": [ma]}, tok)[0] == 400


def test_khop_giao_dich_nha_tro_khac(ctx):
    app, _ = ctx
    tok_a, tok_b = tai_khoan_thu(app), tai_khoan_thu(app)
    _, r = call(app, "POST", "/api/gia-lap/tien-ve", {"kieu": "khong_ma"}, tok_b)
    _, s = call(app, "GET", "/api/state", token=tok_a)
    ma = next(h["ma_hd"] for h in s["hoa_don"] if h["tong"] > h["da_thu"])
    assert call(app, "POST", f"/api/giao-dich/{r['giao_dich']['id']}/khop", {"ma_hd": [ma]}, tok_a)[0] == 400


def test_api_bien_lai_cu_khong_con_va_api_moi_chan_anh_ngoai(ctx):
    """01/12: biên lai quay lại (thay SePay) qua /api/public/bien-lai*; API tải ảnh cũ của 29/11 vẫn gỡ."""
    app, _ = ctx
    _, s = call(app, "GET", "/api/state", token=tai_khoan_thu(app))
    assert "bien_lai" not in s
    t = s["hoa_don"][0]["token"]
    assert call(app, "POST", "/api/public/upload-url", {"t": t, "content_type": "image/jpeg"})[0] == 404
    assert call(app, "POST", "/api/public/bien-lai", {"t": t, "key": "x/bien-lai/1.jpg"})[0] == 403


def test_trang_nguoi_thue_thay_da_thu_sau_khi_tien_ve(ctx):
    app, _ = ctx
    tok = tai_khoan_thu(app)
    _, s = call(app, "GET", "/api/state", token=tok)
    hd = next(h for h in s["hoa_don"] if h["phong"] == "P2" and h["tong"] > h["da_thu"])
    st, pub = call(app, "GET", "/api/public/hoa-don", q={"t": hd["token"]})
    assert st == 200 and pub["con_lai"] == hd["tong"] and pub["thanh_toan"]["noi_dung"] == hd["ma_hd"]
    call(app, "POST", "/api/gia-lap/tien-ve", {"kieu": "dung_ma", "phong": "P2"}, tok)
    st, pub = call(app, "GET", "/api/public/hoa-don", q={"t": hd["token"]})
    assert st == 200 and pub["hoa_don"]["trang_thai"] == "da_thu" and pub["con_lai"] == 0

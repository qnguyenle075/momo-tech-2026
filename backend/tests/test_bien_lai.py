"""Người thuê gửi biên lai trên trang hóa đơn (thay SePay): AI đọc, code đối chiếu, chủ trọ duyệt mới ghi thu."""

from app import auth
from tests.fakes import json_tra_ve
from tests.tro_giup import call, duyet_het, tai_khoan_thu


def _p2(app, tok):
    """Hóa đơn P2 tháng 10 của tài khoản thử: chưa trả đồng nào."""
    _, s = call(app, "GET", "/api/state", token=tok)
    hd = next(h for h in s["hoa_don"] if h["phong"] == "P2" and h["tong"] > h["da_thu"])
    full = app.svc.tra_hoa_don_theo_ma(hd["ma_hd"])[1]
    return full, s["nha_tro"]["ngan_hang"]["so_tk"]


def _gui(app, bedrock, token, doc):
    if doc is not None:
        bedrock.them(json_tra_ve(doc))
    st, up = call(app, "POST", "/api/public/bien-lai/upload-url", {"t": token, "content_type": "image/jpeg"})
    assert st == 200, up
    return call(app, "POST", "/api/public/bien-lai", {"t": token, "key": up["key"]})


def _bien_lai(hd, so_tk, **sua):
    d = {"la_bien_lai": True, "thanh_cong": True, "so_tien": hd["tong"] - hd["da_thu"], "thoi_gian": "01/12/2026 20:10",
         "noi_dung": f"{hd['ma_hd']} chuyen tien phong", "ten_nguoi_nhan": "NHA TRO THU NGHIEM",
         "so_tai_khoan_nhan": "*******" + so_tk[-4:], "ngan_hang": "MB", "ma_giao_dich": "FT1", "dau_hieu_bat_thuong": None}
    return {**d, **sua}


def test_bien_lai_khop_tao_nhap_duyet_moi_ghi_thu(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    hd, so_tk = _p2(app, tok)
    st, r = _gui(app, bedrock, hd["token"], _bien_lai(hd, so_tk))
    assert st == 200 and r == {"ok": True}
    _, s = call(app, "GET", "/api/state", token=tok)
    [n] = [n for n in s["ban_nhap"] if n["loai"] == "bien_lai"]
    assert n["canh_bao"] == [] and "khớp" in n["mo_ta"] and n["payload"]["anh_key"].startswith(f"{auth.doc_token(tok)}/bien-lai/")
    # trang người thuê thấy "chờ xác nhận"; hóa đơn CHƯA thu
    _, pub = call(app, "GET", "/api/public/hoa-don", q={"t": hd["token"]})
    assert pub["hoa_don"]["bien_lai_cho"] and pub["hoa_don"]["trang_thai"] == "chua_thu"
    duyet_het(app, tok)
    _, pub = call(app, "GET", "/api/public/hoa-don", q={"t": hd["token"]})
    assert pub["hoa_don"]["trang_thai"] == "da_thu" and not pub["hoa_don"].get("bien_lai_cho")
    # ảnh biên lai vẫn nằm trên hóa đơn để chủ trọ xem lại sau khi duyệt, và mở được bằng link tạm
    _, s2 = call(app, "GET", "/api/state", token=tok)
    [h2] = [h for h in s2["hoa_don"] if h["ma_hd"] == hd["ma_hd"]]
    assert [x["key"] for x in h2["bien_lai_ds"]] == [n["payload"]["anh_key"]]
    st, x = call(app, "GET", "/api/anh", token=tok, q={"key": n["payload"]["anh_key"]})
    assert st == 200 and x["url"]


def test_canh_bao_khi_bien_lai_lech(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    hd, so_tk = _p2(app, tok)
    _gui(app, bedrock, hd["token"], _bien_lai(hd, so_tk, so_tien=1_000_000, noi_dung="chuyen tien",
                                               so_tai_khoan_nhan="****9999", dau_hieu_bat_thuong="số tiền khác font"))
    _, s = call(app, "GET", "/api/state", token=tok)
    [n] = [n for n in s["ban_nhap"] if n["loai"] == "bien_lai"]
    ma = {c["ma"] for c in n["canh_bao"]}
    assert {"LECH_SO_TIEN", "THIEU_MA", "SAI_TAI_KHOAN", "NGHI_SUA"} <= ma
    assert n["payload"]["so_tien"] == 1_000_000  # duyệt thì chỉ ghi thu đúng số trên biên lai


def test_ai_khong_doc_duoc_van_bao_chu_tro(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    hd, _ = _p2(app, tok)
    bedrock.them(json_tra_ve({}))  # mô hình trả rỗng
    st, up = call(app, "POST", "/api/public/bien-lai/upload-url", {"t": hd["token"]})
    st, r = call(app, "POST", "/api/public/bien-lai", {"t": hd["token"], "key": up["key"]})
    assert st == 200
    _, s = call(app, "GET", "/api/state", token=tok)
    [n] = [n for n in s["ban_nhap"] if n["loai"] == "bien_lai"]
    assert any(c["ma"] == "CHUA_DOC" for c in n["canh_bao"])


def test_gui_lai_thay_ban_cu_va_bo_nhap_het_cho(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    hd, so_tk = _p2(app, tok)
    _gui(app, bedrock, hd["token"], _bien_lai(hd, so_tk))
    _gui(app, bedrock, hd["token"], _bien_lai(hd, so_tk))
    _, s = call(app, "GET", "/api/state", token=tok)
    nhap = [n for n in s["ban_nhap"] if n["loai"] == "bien_lai"]
    assert len(nhap) == 1
    call(app, "POST", f"/api/nhap/{nhap[0]['id']}/huy", {}, tok)
    _, pub = call(app, "GET", "/api/public/hoa-don", q={"t": hd["token"]})
    assert not pub["hoa_don"].get("bien_lai_cho") and pub["hoa_don"]["trang_thai"] == "chua_thu"


def test_chan_anh_ngoai_va_gui_qua_nhieu(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    hd, so_tk = _p2(app, tok)
    st, _ = call(app, "POST", "/api/public/bien-lai", {"t": hd["token"], "key": "nha-tro-khac/bien-lai/x.jpg"})
    assert st == 403
    for _ in range(5):
        assert _gui(app, bedrock, hd["token"], _bien_lai(hd, so_tk))[0] == 200
    st, r = call(app, "POST", "/api/public/bien-lai/upload-url", {"t": hd["token"]})
    assert st == 400 and "nhiều biên lai" in r["loi"]


def test_hoa_don_da_thu_khong_gui_duoc(ctx):
    app, _ = ctx
    tok = tai_khoan_thu(app)
    _, s = call(app, "GET", "/api/state", token=tok)
    da = next(h for h in s["hoa_don"] if h["trang_thai"] == "da_thu")
    token = app.svc.tra_hoa_don_theo_ma(da["ma_hd"])[1]["token"]
    st, r = call(app, "POST", "/api/public/bien-lai/upload-url", {"t": token})
    assert st == 400 and "đã thanh toán đủ" in r["loi"]

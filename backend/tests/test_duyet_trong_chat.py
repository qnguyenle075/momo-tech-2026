"""Duyệt bản nháp ngay trong khung chat: lịch sử phiên trả trạng thái từng bản nháp; duyệt lập hóa đơn thì tin đó có QR."""

from tests.fakes import goi_tool, tra_loi
from tests.tro_giup import call, tai_khoan_thu


def test_trang_thai_nhap_va_qr_trong_lich_su(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(goi_tool("tao_hoa_don_rieng", {"phong": "P1", "mo_ta": "Sửa khóa cửa", "so_tien": 150_000}),
                 tra_loi("Em đã soạn hóa đơn riêng."))
    st, r = call(app, "POST", "/api/chat", {"text": "tạo hóa đơn 150k sửa khóa cửa cho phòng 1"}, tok)
    assert st == 200, r
    [n] = r["ban_nhap"]
    _, p = call(app, "GET", f"/api/phien/{r['phien']}", token=tok)
    assert p["tin"][-1]["nhap"][0]["trang_thai"] == "cho"

    st, kq = call(app, "POST", f"/api/nhap/{n['id']}/duyet", {}, tok)
    assert st == 200 and kq["hoa_don"]
    _, p = call(app, "GET", f"/api/phien/{r['phien']}", token=tok)
    tin = p["tin"][-1]
    assert tin["nhap"][0]["trang_thai"] == "da_duyet" and set(kq["hoa_don"]) <= set(tin["qr"])


def test_bo_nhap_trong_chat(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(goi_tool("them_dieu_chinh", {"phong": "P1", "mo_ta": "sửa vòi nước", "so_tien": 50000}), tra_loi("ok"))
    _, r = call(app, "POST", "/api/chat", {"text": "cộng 50k sửa vòi nước phòng 1"}, tok)
    [n] = r["ban_nhap"]
    call(app, "POST", f"/api/nhap/{n['id']}/huy", {}, tok)
    _, p = call(app, "GET", f"/api/phien/{r['phien']}", token=tok)
    assert p["tin"][-1]["nhap"][0]["trang_thai"] == "da_bo" and "qr" not in p["tin"][-1]

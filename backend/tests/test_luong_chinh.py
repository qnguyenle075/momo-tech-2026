"""Luồng chính đầu cuối: ảnh đồng hồ → hóa đơn → tiền về."""

from app import auth
from tests.fakes import doc_dong_ho, goi_tool, tra_loi
from tests.tro_giup import call, tai_khoan_thu, duyet_het


def test_anh_dong_ho_den_hoa_don_den_tien_ve(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    _, s = call(app, "GET", "/api/state", token=tok)

    # 1. Gửi ảnh đồng hồ phòng 1: mô hình thị giác đọc → agent ghi chỉ số (nháp)
    _, up = call(app, "POST", "/api/upload-url", {"content_type": "image/jpeg"}, tok)
    truoc = s["phong"][0]["chi_so_truoc"]["dien"]
    bedrock.them(
        *doc_dong_ho(truoc + 100),
        goi_tool("ghi_chi_so", {"phong": "P1", "loai": "dien", "gia_tri": truoc + 100, "anh": "A1"}),
        tra_loi("Đã tạo bản nháp chỉ số điện P1."),
    )
    st, r = call(app, "POST", "/api/chat", {"text": "phòng 1", "anh": [up["key"]]}, tok)
    assert st == 200, r
    assert r["anh"]["A1"]["chi_so"] == truoc + 100
    assert r["ban_nhap"][0]["payload"]["anh_key"] == up["key"]
    # mô hình thị giác được gọi với ảnh
    assert "image" in bedrock.calls[0]["messages"][0]["content"][0]

    # 2. Các phòng còn lại gõ tay (qua service) rồi duyệt hết
    svc = app.svc
    ct = auth.doc_token(tok)
    for p in s["phong"][1:]:
        svc.de_xuat_chi_so(ct, p["ma"], "dien", p["chi_so_truoc"]["dien"] + 80)
    duyet_het(app, tok)

    # 3. Lập hóa đơn qua chat → nháp → duyệt
    bedrock.them(goi_tool("lap_hoa_don", {}), tra_loi("Đã tạo bản nháp hóa đơn."))
    call(app, "POST", "/api/chat", {"text": "lập hóa đơn tháng này"}, tok)
    duyet_het(app, tok)
    _, s = call(app, "GET", "/api/state", token=tok)
    ky = s["ky_hien_tai"]
    hd_p1 = next(h for h in s["hoa_don"] if h["ky"] == ky and h["phong"] == "P1")
    # P1: 2 người, điện 100 số
    assert hd_p1["tong"] == 2_500_000 + 100 * 3_500 + 2 * 100_000 + 50_000 + 2 * 20_000 + 2 * 100_000  # + 2 xe máy
    assert any(d["mo_ta"] == "Gửi xe (2 chiếc)" and d["thanh_tien"] == 200_000 for d in hd_p1["dong"])

    # 4. Trừ tiền sau khi đã lập → hóa đơn tự tính lại
    bedrock.them(goi_tool("them_dieu_chinh", {"phong": "P1", "mo_ta": "Sửa vòi", "so_tien": -200000}), tra_loi("ok"))
    call(app, "POST", "/api/chat", {"text": "phòng 1 trừ 200k sửa vòi"}, tok)
    duyet_het(app, tok)
    _, s = call(app, "GET", "/api/state", token=tok)
    hd_p1b = next(h for h in s["hoa_don"] if h["ky"] == ky and h["phong"] == "P1")
    assert hd_p1b["tong"] == hd_p1["tong"] - 200_000
    assert hd_p1b["ma_hd"] == hd_p1["ma_hd"]  # giữ nguyên mã để QR cũ vẫn đúng

    # 5. Tiền về đúng mã → tự khớp, không gọi AI
    n_calls = len(bedrock.calls)
    st, r = call(app, "POST", "/api/gia-lap/tien-ve", {"kieu": "dung_ma", "phong": "P1"}, tok)
    assert st == 200, r
    assert r["giao_dich"]["trang_thai"] == "da_khop" and len(bedrock.calls) == n_calls

    # 6. Tiền về không có mã → để "chưa khớp", không gọi AI → chủ trọ chọn hóa đơn
    _, s = call(app, "GET", "/api/state", token=tok)
    hd_p4 = next(h for h in s["hoa_don"] if h["ky"] == ky and h["phong"] == "P4")
    n_calls = len(bedrock.calls)
    st, r = call(app, "POST", "/api/gia-lap/tien-ve", {"kieu": "khong_ma", "phong": "4"}, tok)
    assert st == 200, r
    assert r["giao_dich"]["trang_thai"] == "chua_khop" and len(bedrock.calls) == n_calls
    st, r = call(app, "POST", f"/api/giao-dich/{r['giao_dich']['id']}/khop", {"ma_hd": [hd_p4["ma_hd"]]}, tok)
    assert st == 200 and r["giao_dich"]["trang_thai"] == "da_khop", r
    _, s = call(app, "GET", "/api/state", token=tok)
    assert next(h for h in s["hoa_don"] if h["ma_hd"] == hd_p4["ma_hd"])["trang_thai"] == "da_thu"

    # 7. Trả thiếu → thu một phần
    st, r = call(app, "POST", "/api/gia-lap/tien-ve", {"kieu": "thieu", "phong": "P6"}, tok)
    assert "thiếu" in r["giao_dich"]["ghi_chu"]

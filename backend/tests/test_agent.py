"""Agent chat: tool, chốt chặn, ngân sách AI."""

from app import auth, config
from tests.fakes import goi_tool, tra_loi
from tests.tro_giup import call, tai_khoan_thu, duyet_het


def test_tao_nha_tro_bang_chat(ctx):
    app, bedrock = ctx
    _, d = call(app, "POST", "/api/dang-ky", {"ten_dang_nhap": "chutro2", "mat_khau": "matkhau123"})
    tok = d["token"]
    bedrock.them(
        goi_tool("tao_nha_tro", {"so_phong": 4, "gia_phong": 2500000, "don_gia_dien": 3500,
                                 "cach_tinh_nuoc": "theo_nguoi", "don_gia_nuoc": 100000,
                                 "phi_co_dinh": [{"ten": "Wifi", "so_tien": 50000}]}),
        tra_loi("Em đã tạo bản nháp, anh bấm Duyệt nhé."),
    )
    st, r = call(app, "POST", "/api/chat", {"text": "4 phòng 2tr5, điện 3k5, nước 100k/người, wifi 50k mỗi phòng"}, tok)
    assert st == 200, r
    assert r["tool"] == ["tao_nha_tro"] and len(r["ban_nhap"]) == 1
    assert "<thinking>" not in r["tra_loi"]
    _, s = call(app, "GET", "/api/state", token=tok)
    assert s["phong"] == []  # chưa duyệt thì chưa tạo
    duyet_het(app, tok)
    _, s = call(app, "GET", "/api/state", token=tok)
    assert [p["ma"] for p in s["phong"]] == ["P1", "P2", "P3", "P4"]
    assert s["nha_tro"]["bang_gia"]["gia_phong"] == 2_500_000


def test_tra_cuu_khong_tao_nhap(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(goi_tool("tra_cuu_cong_no", {}), tra_loi("P2 và P5 còn nợ."))
    st, r = call(app, "POST", "/api/chat", {"text": "ai còn nợ"}, tok)
    assert st == 200 and r["ban_nhap"] == []
    # kết quả tool được gửi lại cho mô hình
    tool_result = bedrock.calls[-1]["messages"][-1]["content"][0]["toolResult"]["content"][0]["json"]
    assert tool_result["so_phong_no"] == 2


def test_cong_no_khi_mo_hinh_tu_dien_ky_hien_tai(ctx):
    """Lỗi thật trên AWS 28/11: Nova điền kỳ hiện tại (chưa có hóa đơn) → trả lời sai 'không ai nợ'."""
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    _, s = call(app, "GET", "/api/state", token=tok)
    bedrock.them(goi_tool("tra_cuu_cong_no", {"ky": s["ky_hien_tai"]}),
                 tra_loi("<response>P2 và P5 còn nợ.</response>"))
    _, r = call(app, "POST", "/api/chat", {"text": "ai còn nợ"}, tok)
    res = bedrock.calls[-1]["messages"][-1]["content"][0]["toolResult"]["content"][0]["json"]
    assert res["so_phong_no"] == 0 and len(res["tat_ca_cac_ky"]) == 2 and "mọi kỳ" in res["ghi_chu"]
    assert r["tra_loi"] == "P2 và P5 còn nợ."  # đã bỏ thẻ <response>


def test_xem_hoa_don_khong_ky_lay_hoa_don_con_no(ctx):
    """Lỗi thật trên AWS 28/11: 'nhắc phòng 2 đóng tiền tháng trước' → tool lấy kỳ hiện tại (chưa có hóa đơn)."""
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(goi_tool("xem_hoa_don", {"phong": "P2"}), tra_loi("ok"))
    call(app, "POST", "/api/chat", {"text": "nhắc phòng 2 đóng tiền"}, tok)
    res = bedrock.calls[-1]["messages"][-1]["content"][0]["toolResult"]["content"][0]["json"]
    assert res["phong"] == "P2" and res["con_lai"] > 0 and "/hoa-don?t=" in res["link_thanh_toan"]
    # chỉ rõ kỳ chưa có hóa đơn → vẫn trả về hóa đơn còn nợ thay vì báo lỗi
    _, s = call(app, "GET", "/api/state", token=tok)
    bedrock.them(goi_tool("xem_hoa_don", {"phong": "P2", "ky": s["ky_hien_tai"]}), tra_loi("ok"))
    call(app, "POST", "/api/chat", {"text": "nhắc phòng 2"}, tok)
    res = bedrock.calls[-1]["messages"][-1]["content"][0]["toolResult"]["content"][0]["json"]
    assert res["con_lai"] > 0


def test_chan_mo_hinh_noi_da_lam_ma_khong_goi_tool(ctx):
    """Lỗi thật trên AWS 28/11: 'trừ phòng 4 một trăm rưỡi' → Nova trả lời 'Đã ghi khoản trừ' mà không gọi tool."""
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(
        tra_loi("Tốt! Đã ghi khoản trừ 150,000 VND cho phòng P4."),  # bịa
        goi_tool("them_dieu_chinh", {"phong": "P4", "mo_ta": "Bóng đèn", "so_tien": -150000}),
        tra_loi("Đã tạo bản nháp trừ 150.000đ cho P4, anh/chị bấm Duyệt nhé."),
    )
    st, r = call(app, "POST", "/api/chat", {"text": "trừ phòng 4 một trăm rưỡi tiền bóng đèn"}, tok)
    assert st == 200 and r["tool"] == ["them_dieu_chinh"] and len(r["ban_nhap"]) == 1
    assert bedrock.calls[1]["messages"][-1]["content"][0]["text"].startswith("(Hệ thống")


def test_dieu_chinh_ky_cu_da_thu_chuyen_sang_ky_hien_tai(ctx):
    """Lỗi thật trên AWS 28/11: hoàn 50k tháng 10 (đã thu đủ) → khoản trừ không bao giờ hiện trên hóa đơn nào."""
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    _, s = call(app, "GET", "/api/state", token=tok)
    ky_nay = s["ky_hien_tai"]
    ky_truoc = next(h["ky"] for h in s["hoa_don"] if h["phong"] == "P4" and h["ky"] < ky_nay and h["trang_thai"] == "da_thu")
    bedrock.them(goi_tool("them_dieu_chinh", {"phong": "P4", "mo_ta": "Trả lại tiền rác tính dư", "so_tien": -50000,
                                              "ky": ky_truoc}), tra_loi("ok"))
    _, r = call(app, "POST", "/api/chat", {"text": "phòng 4 trừ 50k tiền rác tháng trước tính dư"}, tok)
    n = r["ban_nhap"][0]
    assert n["payload"]["ky"] == ky_nay and n["canh_bao"][0]["ma"] == "CHUYEN_KY"
    assert "50.000đ" in n["mo_ta"]  # tiền viết kiểu Việt Nam
    # hóa đơn kỳ trước còn nợ (P2) thì vẫn điều chỉnh đúng kỳ đó
    ky_p2 = next(h["ky"] for h in s["hoa_don"] if h["phong"] == "P2" and h["trang_thai"] != "da_thu")
    d = app.svc.de_xuat_dieu_chinh(auth.doc_token(tok), "P2", "Giảm giá", -100000, ky_p2)
    assert d["payload"]["ky"] == ky_p2 and d["canh_bao"] == []


def test_khong_lo_ten_tool_cho_chu_tro(ctx):
    """Lỗi thật trên AWS 28/11: sau khi bị nhắc, Nova liệt kê tên tool và 'chưa gọi tool' cho chủ trọ."""
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(
        tra_loi("Đã trừ 50k cho phòng 4."),
        tra_loi("Hiện chưa có bản nháp vì chưa gọi tool. Thêm khoản cộng/trừ → dùng `them_dieu_chinh`."),
    )
    _, r = call(app, "POST", "/api/chat", {"text": "phòng 4 trừ thêm 50k"}, tok)
    assert "tool" not in r["tra_loi"] and "them_dieu_chinh" not in r["tra_loi"]
    assert "nói rõ hơn" in r["tra_loi"]


def test_khong_nhac_khi_tra_loi_binh_thuong(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(tra_loi("Chào anh, em có thể giúp gì?"))
    st, r = call(app, "POST", "/api/chat", {"text": "chào"}, tok)
    assert st == 200 and len(bedrock.calls) == 1


def test_tool_loi_tra_ve_cho_mo_hinh(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(goi_tool("ghi_chi_so", {"phong": "P99", "loai": "dien", "gia_tri": 5}), tra_loi("Không có phòng 99."))
    st, r = call(app, "POST", "/api/chat", {"text": "điện phòng 99 là 5"}, tok)
    assert st == 200 and r["ban_nhap"] == []
    res = bedrock.calls[-1]["messages"][-1]["content"][0]["toolResult"]
    assert res["status"] == "error"


def test_het_ngan_sach(ctx, monkeypatch):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    monkeypatch.setattr(config, "BUDGET_USD", 0.0001)
    app.store.incr("USAGE", "TOTAL", {"micro_usd": 1000})
    st, r = call(app, "POST", "/api/chat", {"text": "ai còn nợ"}, tok)
    assert st == 429 and bedrock.calls == []


def test_chi_phi_duoc_ghi(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(tra_loi("Chào anh"))
    call(app, "POST", "/api/chat", {"text": "chào"}, tok)
    _, c = call(app, "GET", "/api/chi-phi", token=tok)
    assert c["so_lan_goi"] == 1 and c["token_vao"] == 1000 and c["usd_uoc_tinh"] > 0

import json

import pytest

from app import auth, config
from app.ai import AI
from app.handler import App
from app.store import MemoryStore
from tests.fakes import FakeBedrock, FakeFiles, doc_dong_ho, goi_tool, json_tra_ve, tra_loi


@pytest.fixture
def ctx():
    store = MemoryStore()
    bedrock = FakeBedrock()
    app = App(store, AI(store, client=bedrock), files_mod=FakeFiles())
    return app, bedrock


def call(app, method, path, body=None, token=None, q=None, headers=None):
    h = dict(headers or {})
    if token:
        h["Authorization"] = f"Bearer {token}"
    r = app.handle({
        "requestContext": {"http": {"method": method}}, "rawPath": path, "headers": h,
        "queryStringParameters": q, "body": json.dumps(body) if body is not None else None,
    })
    return r["statusCode"], json.loads(r["body"])


def demo(app):
    st, d = call(app, "POST", "/api/demo/start")
    assert st == 200
    return d["token"]


def duyet_het(app, tok):
    _, s = call(app, "GET", "/api/state", token=tok)
    for n in s["ban_nhap"]:
        st, d = call(app, "POST", f"/api/nhap/{n['id']}/duyet", token=tok)
        assert st == 200, d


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
    st, r = call(app, "POST", "/api/chat", {"text": "4 phòng 2tr5, điện 3k5, nước 100k/người, wifi 50k"}, tok)
    assert st == 200, r
    assert r["tool"] == ["tao_nha_tro"] and len(r["ban_nhap"]) == 1
    assert "<thinking>" not in r["tra_loi"]
    _, s = call(app, "GET", "/api/state", token=tok)
    assert s["phong"] == []  # chưa duyệt thì chưa tạo
    duyet_het(app, tok)
    _, s = call(app, "GET", "/api/state", token=tok)
    assert [p["ma"] for p in s["phong"]] == ["P1", "P2", "P3", "P4"]
    assert s["nha_tro"]["bang_gia"]["gia_phong"] == 2_500_000


def test_anh_dong_ho_den_hoa_don_den_tien_ve(ctx):
    app, bedrock = ctx
    tok = demo(app)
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
    assert hd_p1["tong"] == 2_500_000 + 100 * 3_500 + 2 * 100_000 + 50_000 + 2 * 20_000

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
    st, r = call(app, "POST", "/api/demo/tien-ve", {"kieu": "dung_ma", "phong": "P1"}, tok)
    assert st == 200, r
    assert r["giao_dich"]["trang_thai"] == "da_khop" and len(bedrock.calls) == n_calls

    # 6. Tiền về không có mã → để "chưa khớp", không gọi AI → chủ trọ chọn hóa đơn
    _, s = call(app, "GET", "/api/state", token=tok)
    hd_p4 = next(h for h in s["hoa_don"] if h["ky"] == ky and h["phong"] == "P4")
    n_calls = len(bedrock.calls)
    st, r = call(app, "POST", "/api/demo/tien-ve", {"kieu": "khong_ma", "phong": "4"}, tok)
    assert st == 200, r
    assert r["giao_dich"]["trang_thai"] == "chua_khop" and len(bedrock.calls) == n_calls
    st, r = call(app, "POST", f"/api/giao-dich/{r['giao_dich']['id']}/khop", {"ma_hd": [hd_p4["ma_hd"]]}, tok)
    assert st == 200 and r["giao_dich"]["trang_thai"] == "da_khop", r
    _, s = call(app, "GET", "/api/state", token=tok)
    assert next(h for h in s["hoa_don"] if h["ma_hd"] == hd_p4["ma_hd"])["trang_thai"] == "da_thu"

    # 7. Trả thiếu → thu một phần
    st, r = call(app, "POST", "/api/demo/tien-ve", {"kieu": "thieu", "phong": "P6"}, tok)
    assert "thiếu" in r["giao_dich"]["ghi_chu"]

    # 8. Người thuê mở link, gửi biên lai
    _, s = call(app, "GET", "/api/state", token=tok)
    hd_p1c = next(h for h in s["hoa_don"] if h["ma_hd"] == hd_p1["ma_hd"])
    st, pub = call(app, "GET", "/api/public/hoa-don", q={"t": hd_p1c["token"]})
    assert st == 200 and pub["hoa_don"]["trang_thai"] == "da_thu"
    _, up = call(app, "POST", "/api/public/upload-url", {"t": hd_p1c["token"], "content_type": "image/jpeg"})
    bedrock.them(json_tra_ve({"loai": "bien_lai", "so_tien": hd_p1b["tong"], "do_tin_cay": 0.9}))
    st, r = call(app, "POST", "/api/public/bien-lai", {"t": hd_p1c["token"], "key": up["key"]})
    assert r["ket_qua"] == "khop"

    # 9. Biên lai không có tiền về tương ứng → cảnh báo
    hd_p3 = next(h for h in s["hoa_don"] if h["ky"] == ky and h["phong"] == "P3")
    _, up = call(app, "POST", "/api/public/upload-url", {"t": hd_p3["token"], "content_type": "image/jpeg"})
    bedrock.them(json_tra_ve({"loai": "bien_lai", "so_tien": hd_p3["tong"], "do_tin_cay": 0.9}))
    st, r = call(app, "POST", "/api/public/bien-lai", {"t": hd_p3["token"], "key": up["key"]})
    assert r["ket_qua"] == "chua_thay_tien_ve"


def test_anh_mo_yeu_cau_chup_lai_khong_tao_nhap(ctx):
    """Yêu cầu của đội: ảnh mờ thì yêu cầu chụp lại, không đoán số."""
    app, bedrock = ctx
    tok = demo(app)
    _, up = call(app, "POST", "/api/upload-url", {"content_type": "image/jpeg"}, tok)
    bedrock.them(
        # hai mô hình đọc ra hai số khác nhau → code phải bỏ số, yêu cầu chụp lại
        *doc_dong_ho(4123, 412),
        goi_tool("ghi_chi_so", {"phong": "P1", "loai": "dien", "gia_tri": 4123, "anh": "A1"}),
        tra_loi("Ảnh phòng 1 bị mờ, anh chụp lại giúp em nhé."),
    )
    st, r = call(app, "POST", "/api/chat", {"text": "phòng 1", "anh": [up["key"]]}, tok)
    assert st == 200 and r["ban_nhap"] == []
    assert r["anh"]["A1"]["can_chup_lai"] is True and r["anh"]["A1"]["chi_so"] is None
    assert "khác nhau" in r["anh"]["A1"]["ly_do_chup_lai"]
    mo_ta = bedrock.calls[3]["messages"][-1]["content"][0]["text"]  # mô tả ảnh gửi cho agent
    assert "chưa đọc chắc chắn" in mo_ta
    assert "4123" not in mo_ta  # P1 kỳ trước 1397 → cả 412 và 4123 đều vô lý, không đưa ra làm gợi ý  # kèm số gợi ý để chủ trọ xác nhận
    assert r["anh"]["A1"]["anh_cat_key"].endswith("-cat.jpg")  # dải số đã cắt được lưu để xem
    res = bedrock.calls[4]["messages"][-1]["content"][0]["toolResult"]
    assert res["status"] == "error" and "chụp lại" in res["content"][0]["json"]["loi"]


def test_so_doc_tu_anh_vo_ly_thi_khong_tao_nhap(ctx):
    """Lỗi thật benchmark: cả 2 mô hình cùng đọc 412 thay vì 4124 → chặn bằng chỉ số kỳ trước."""
    app, bedrock = ctx
    tok = demo(app)
    _, s = call(app, "GET", "/api/state", token=tok)
    truoc = s["phong"][2]["chi_so_truoc"]["dien"]  # P3: 11630
    _, up = call(app, "POST", "/api/upload-url", {"content_type": "image/jpeg"}, tok)
    bedrock.them(*doc_dong_ho(1171), goi_tool("ghi_chi_so", {"phong": "P3", "loai": "dien", "gia_tri": 1171, "anh": "A1"}),
                 tra_loi("Số đọc từ ảnh không hợp lý, anh kiểm tra giúp em."))
    _, r = call(app, "POST", "/api/chat", {"text": "phòng 3", "anh": [up["key"]]}, tok)
    assert r["ban_nhap"] == []
    loi = bedrock.calls[-1]["messages"][-1]["content"][0]["toolResult"]["content"][0]["json"]["loi"]
    assert str(truoc) in loi and "không hợp lý" in loi
    # gõ tay thì vẫn ghi được (chủ trọ tự chịu trách nhiệm với số mình gõ)
    bedrock.them(goi_tool("ghi_chi_so", {"phong": "P3", "loai": "dien", "gia_tri": 11718}), tra_loi("ok"))
    _, r = call(app, "POST", "/api/chat", {"text": "điện phòng 3 là 11718"}, tok)
    assert len(r["ban_nhap"]) == 1


def test_chuan_hoa_doc_anh():
    from app.ai import chuan_hoa_doc_anh

    assert chuan_hoa_doc_anh({"loai": "dong_ho_dien", "chi_so": 11718, "do_tin_cay": 0.95})["can_chup_lai"] is False
    d = chuan_hoa_doc_anh({"loai": "dong_ho_nuoc", "chi_so": None, "do_tin_cay": 0.9})
    assert d["can_chup_lai"] is True and d["ly_do_chup_lai"]
    d = chuan_hoa_doc_anh({"loai": "dong_ho_nuoc", "chi_so": 801, "do_tin_cay": 0.9, "can_chup_lai": True})
    assert d["chi_so"] is None  # mô hình tự báo mờ thì không dùng số
    assert chuan_hoa_doc_anh({"loai": "bien_lai", "so_tien": 500000, "do_tin_cay": 0.3})["can_chup_lai"] is False


def test_tra_cuu_khong_tao_nhap(ctx):
    app, bedrock = ctx
    tok = demo(app)
    bedrock.them(goi_tool("tra_cuu_cong_no", {}), tra_loi("P2 và P5 còn nợ."))
    st, r = call(app, "POST", "/api/chat", {"text": "ai còn nợ"}, tok)
    assert st == 200 and r["ban_nhap"] == []
    # kết quả tool được gửi lại cho mô hình
    tool_result = bedrock.calls[-1]["messages"][-1]["content"][0]["toolResult"]["content"][0]["json"]
    assert tool_result["so_phong_no"] == 2


def test_cong_no_khi_mo_hinh_tu_dien_ky_hien_tai(ctx):
    """Lỗi thật trên AWS 28/11: Nova điền kỳ hiện tại (chưa có hóa đơn) → trả lời sai 'không ai nợ'."""
    app, bedrock = ctx
    tok = demo(app)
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
    tok = demo(app)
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
    tok = demo(app)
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
    tok = demo(app)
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
    tok = demo(app)
    bedrock.them(
        tra_loi("Đã trừ 50k cho phòng 4."),
        tra_loi("Hiện chưa có bản nháp vì chưa gọi tool. Thêm khoản cộng/trừ → dùng `them_dieu_chinh`."),
    )
    _, r = call(app, "POST", "/api/chat", {"text": "phòng 4 trừ thêm 50k"}, tok)
    assert "tool" not in r["tra_loi"] and "them_dieu_chinh" not in r["tra_loi"]
    assert "nói rõ hơn" in r["tra_loi"]


def test_khong_nhac_khi_tra_loi_binh_thuong(ctx):
    app, bedrock = ctx
    tok = demo(app)
    bedrock.them(tra_loi("Chào anh, em có thể giúp gì?"))
    st, r = call(app, "POST", "/api/chat", {"text": "chào"}, tok)
    assert st == 200 and len(bedrock.calls) == 1


def test_tool_loi_tra_ve_cho_mo_hinh(ctx):
    app, bedrock = ctx
    tok = demo(app)
    bedrock.them(goi_tool("ghi_chi_so", {"phong": "P99", "loai": "dien", "gia_tri": 5}), tra_loi("Không có phòng 99."))
    st, r = call(app, "POST", "/api/chat", {"text": "điện phòng 99 là 5"}, tok)
    assert st == 200 and r["ban_nhap"] == []
    res = bedrock.calls[-1]["messages"][-1]["content"][0]["toolResult"]
    assert res["status"] == "error"


def test_chi_so_giam_co_canh_bao(ctx):
    app, bedrock = ctx
    tok = demo(app)
    bedrock.them(goi_tool("ghi_chi_so", {"phong": "P1", "loai": "dien", "gia_tri": 5}), tra_loi("ok"))
    _, r = call(app, "POST", "/api/chat", {"text": "điện phòng 1 là 5"}, tok)
    assert r["ban_nhap"][0]["canh_bao"][0]["ma"] == "CHI_SO_GIAM"


def test_het_ngan_sach(ctx, monkeypatch):
    app, bedrock = ctx
    tok = demo(app)
    monkeypatch.setattr(config, "BUDGET_USD", 0.0001)
    app.store.incr("USAGE", "TOTAL", {"micro_usd": 1000})
    st, r = call(app, "POST", "/api/chat", {"text": "ai còn nợ"}, tok)
    assert st == 429 and bedrock.calls == []


def test_chi_phi_duoc_ghi(ctx):
    app, bedrock = ctx
    tok = demo(app)
    bedrock.them(tra_loi("Chào anh"))
    call(app, "POST", "/api/chat", {"text": "chào"}, tok)
    _, c = call(app, "GET", "/api/chi-phi", token=tok)
    assert c["so_lan_goi"] == 1 and c["token_vao"] == 1000 and c["usd_uoc_tinh"] > 0


def test_khong_doc_anh_cua_nha_tro_khac(ctx):
    app, _ = ctx
    tok = demo(app)
    st, _ = call(app, "POST", "/api/chat", {"text": "x", "anh": ["nha-tro-khac/anh/1.jpg"]}, tok)
    assert st == 403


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


def test_gia_lap_chi_cho_demo(ctx):
    app, _ = ctx
    _, d = call(app, "POST", "/api/dang-ky", {"ten_dang_nhap": "chutro4", "mat_khau": "matkhau123"})
    assert call(app, "POST", "/api/demo/tien-ve", {"kieu": "dung_ma"}, d["token"])[0] == 403


def test_ghep_anh_voi_phong():
    from app.agent import doi_ma_anh, ghep_anh_voi_phong

    assert ghep_anh_voi_phong("lần lượt phòng 3, 4, 2", 3) == ["P3", "P4", "P2"]
    assert ghep_anh_voi_phong("phòng 1 và 2", 2) == ["P1", "P2"]
    assert ghep_anh_voi_phong("P5", 1) == ["P5"]
    assert ghep_anh_voi_phong("phòng 3", 2) is None  # số phòng ≠ số ảnh → để mô hình hỏi lại
    assert ghep_anh_voi_phong("chốt số giúp em", 1) is None
    assert doi_ma_anh("Kiểm tra lại ảnh A2 và A3") == "Kiểm tra lại ảnh 2 và ảnh 3"


def test_ba_anh_lan_luot_ghep_dung_phong(ctx):
    """Lỗi thật trên AWS 28/11: 'lần lượt phòng 3, 4, 2' nhưng mô hình gán ảnh 2 (của P4) cho P2."""
    app, bedrock = ctx
    app.agent.so_luong_song_song = 1  # Bedrock giả trả phản hồi theo thứ tự → đọc tuần tự trong test
    tok = demo(app)
    keys = [call(app, "POST", "/api/upload-url", {"content_type": "image/jpeg"}, tok)[1]["key"] for _ in range(3)]
    bedrock.them(
        *doc_dong_ho(11718), *doc_dong_ho(10111), *doc_dong_ho(12268),
        goi_tool("ghi_chi_so", {"phong": "P2", "loai": "dien", "gia_tri": 10111, "anh": "A2"}),  # gán sai
        goi_tool("ghi_chi_so", {"phong": "P4", "loai": "dien", "gia_tri": 10111, "anh": "A2"}),  # sửa lại
        tra_loi("Đã tạo bản nháp cho ảnh A2."),
    )
    st, r = call(app, "POST", "/api/chat", {"text": "lần lượt phòng 3, 4, 2", "anh": keys}, tok)
    assert st == 200
    mo_ta = bedrock.calls[9]["messages"][-1]["content"][0]["text"]
    assert "của phòng P3" in mo_ta and "của phòng P4" in mo_ta and "của phòng P2" in mo_ta
    loi = bedrock.calls[10]["messages"][-1]["content"][0]["toolResult"]["content"][0]["json"]["loi"]
    assert "của phòng P4" in loi
    assert [n["payload"]["ma"] for n in r["ban_nhap"]] == ["P4"]
    assert "A2" not in r["tra_loi"] and "ảnh 2" in r["tra_loi"]


def test_doi_ma_anh_viet_hoa_va_loc_goi_y(ctx):
    from app.agent import doi_ma_anh

    assert doi_ma_anh("Ảnh A1 của phòng P3") == "Ảnh 1 của phòng P3"  # lỗi thật: ra "Ảnh ảnh 1"
    app, bedrock = ctx
    app.agent.so_luong_song_song = 1
    tok = demo(app)
    _, up = call(app, "POST", "/api/upload-url", {"content_type": "image/jpeg"}, tok)
    bedrock.them(*doc_dong_ho(11718, 111718), tra_loi("Có phải 11718 không ạ?"))
    call(app, "POST", "/api/chat", {"text": "phòng 3", "anh": [up["key"]]}, tok)
    mo_ta = bedrock.calls[3]["messages"][-1]["content"][0]["text"]
    assert "11718" in mo_ta and "111718" not in mo_ta  # kỳ trước P3 = 11630 → 111718 vô lý, bị loại


def _lap_hoa_don_ky_nay_cho_p2(app, tok):
    svc, ct = app.svc, auth.doc_token(tok)
    ky = svc.ky_hien_tai()
    svc.de_xuat_chi_so(ct, "P2", "dien", svc.chi_so_truoc(ct, ky, "P2", "dien") + 80)
    duyet_het(app, tok)
    svc.de_xuat_lap_hoa_don(ct)
    duyet_het(app, tok)


def test_gia_lap_tra_gop(ctx):
    app, _ = ctx
    tok = demo(app)
    _lap_hoa_don_ky_nay_cho_p2(app, tok)
    st, r = call(app, "POST", "/api/demo/tien-ve", {"kieu": "gop", "phong": "P2"}, tok)
    assert st == 200, r
    assert r["giao_dich"]["trang_thai"] == "da_khop" and len(r["giao_dich"]["phan_bo"]) == 2
    _, s = call(app, "GET", "/api/state", token=tok)
    assert all(h["trang_thai"] == "da_thu" for h in s["hoa_don"] if h["phong"] == "P2")


def test_gia_lap_tra_gop_khong_co_phong_no_2_ky(ctx):
    app, _ = ctx
    st, r = call(app, "POST", "/api/demo/tien-ve", {"kieu": "gop"}, demo(app))
    assert st == 400 and "2 kỳ" in r["loi"]


def test_gia_lap_kieu_la(ctx):
    app, _ = ctx
    assert call(app, "POST", "/api/demo/tien-ve", {"kieu": "lon_xon"}, demo(app))[0] == 400


def test_bo_qua_giao_dich(ctx):
    app, _ = ctx
    tok = demo(app)
    _, r = call(app, "POST", "/api/demo/tien-ve", {"kieu": "khong_ma"}, tok)
    gd_id = r["giao_dich"]["id"]
    st, r = call(app, "POST", f"/api/giao-dich/{gd_id}/bo-qua", {}, tok)
    assert st == 200 and r["giao_dich"]["trang_thai"] == "bo_qua"
    _, s = call(app, "GET", "/api/state", token=tok)
    assert next(g for g in s["giao_dich"] if g["id"] == gd_id)["trang_thai"] == "bo_qua"
    ma = next(h["ma_hd"] for h in s["hoa_don"] if h["tong"] > h["da_thu"])
    assert call(app, "POST", f"/api/giao-dich/{gd_id}/khop", {"ma_hd": [ma]}, tok)[0] == 400


def test_khop_giao_dich_nha_tro_khac(ctx):
    app, _ = ctx
    tok_a, tok_b = demo(app), demo(app)
    _, r = call(app, "POST", "/api/demo/tien-ve", {"kieu": "khong_ma"}, tok_b)
    _, s = call(app, "GET", "/api/state", token=tok_a)
    ma = next(h["ma_hd"] for h in s["hoa_don"] if h["tong"] > h["da_thu"])
    assert call(app, "POST", f"/api/giao-dich/{r['giao_dich']['id']}/khop", {"ma_hd": [ma]}, tok_a)[0] == 400

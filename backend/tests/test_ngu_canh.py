"""Agent thấy dữ liệu thật (sổ trọ trong system prompt + tool tra cứu) và nhớ việc đã làm giữa các lượt."""

from tests.fakes import goi_tool, tra_loi
from tests.tro_giup import call, duyet_het, tai_khoan_thu


def _system(bedrock, i=-1):
    return bedrock.calls[i]["system"][0]["text"]


def _tool_kq(bedrock, i=-1):
    return bedrock.calls[i]["messages"][-1]["content"][0]["toolResult"]["content"][0]["json"]


def test_system_prompt_co_so_tro_hien_tai(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(tra_loi("Dạ, P2 chưa chốt số ạ."))
    call(app, "POST", "/api/chat", {"text": "phòng 2 chốt số chưa"}, tok)
    sp = _system(bedrock)
    assert "SỔ TRỌ HIỆN TẠI" in sp
    from app import ky as K

    thang_truoc = K.ten_ky(K.ky_truoc(app.svc.ky_hien_tai()))  # dữ liệu thử tính theo ngày hôm nay
    assert "P2: Trần Thị Bình" in sp and f"điện: mốc 12180 (số chốt {thang_truoc}, đã đủ để tính) → số mới kỳ này CHƯA CÓ" in sp
    assert "còn nợ 2.873.000đ" in sp  # nợ từng phòng, không bắt mô hình tự cộng
    assert "Bảng giá: phòng 2.500.000đ/tháng; điện 3.500đ/số; nước 100.000đ/người" in sp and "Wifi 50.000đ/phòng" in sp
    assert "chưa lập được hóa đơn kỳ này: chưa có chỉ số điện" in sp  # biết vì sao chưa lập được
    assert "Bản nháp đang chờ chủ trọ duyệt, CHƯA có hiệu lực (0)" in sp


def test_so_tro_cap_nhat_theo_ban_nhap_moi(ctx):
    """Lượt sau phải thấy bản nháp lượt trước tạo ra (lỗi cũ: agent không biết gì đang chờ duyệt)."""
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(goi_tool("them_dieu_chinh", {"phong": "P4", "mo_ta": "Bóng đèn", "so_tien": -150000}),
                 tra_loi("Đã tạo bản nháp trừ 150.000đ cho P4."), tra_loi("Còn 1 bản nháp."))
    call(app, "POST", "/api/chat", {"text": "trừ phòng 4 150k tiền bóng đèn"}, tok)
    call(app, "POST", "/api/chat", {"text": "còn gì chưa duyệt không"}, tok)
    sp = _system(bedrock)
    assert "CHƯA có hiệu lực (1)" in sp and "P4" in sp and "150.000đ" in sp
    # duyệt xong thì khoản trừ hiện trong dòng của P4
    duyet_het(app, tok)
    bedrock.them(tra_loi("ok"))
    call(app, "POST", "/api/chat", {"text": "phòng 4 sao rồi"}, tok)
    assert "cộng/trừ kỳ này: Bóng đèn -150.000đ" in _system(bedrock)


def _nha_tro_nuoc_theo_khoi(app, bedrock):
    """Lỗi thật 30/11: P2 có chỉ số đầu điện 245, CHƯA có chỉ số đầu nước → agent hỏi lặp lại mãi."""
    _, d = call(app, "POST", "/api/dang-ky", {"ten_dang_nhap": "chutro_nuoc", "mat_khau": "matkhau123"})
    tok = d["token"]
    bedrock.them(
        goi_tool("tao_nha_tro", {"so_phong": 2, "gia_phong": 2000000, "don_gia_dien": 3500,
                                 "cach_tinh_nuoc": "theo_khoi", "don_gia_nuoc": 15000}),
        tra_loi("ok"),
        goi_tool("cap_nhat_phong", {"phong": "P2", "ten_nguoi_thue": "Trung", "so_nguoi": 1, "chi_so_dau_dien": 245}),
        tra_loi("ok"),
    )
    call(app, "POST", "/api/chat", {"text": "2 phòng 2tr, điện 3k5, nước 15k/khối"}, tok)
    duyet_het(app, tok)
    call(app, "POST", "/api/chat", {"text": "phòng 2 anh Trung, điện đầu 245"}, tok)
    duyet_het(app, tok)
    return tok


def test_thay_ca_nuoc_va_chi_so_dau_con_thieu(ctx):
    app, bedrock = ctx
    tok = _nha_tro_nuoc_theo_khoi(app, bedrock)
    bedrock.them(goi_tool("xem_phong", {"phong": "P2"}), tra_loi("P2 đã có chỉ số đầu điện 245, còn thiếu chỉ số đầu nước."))
    call(app, "POST", "/api/chat", {"text": "có rồi mà"}, tok)
    sp = _system(bedrock, -2)
    assert "điện: mốc 245 (chỉ số đầu, đã đủ để tính) → số mới kỳ này CHƯA CÓ" in sp and "nước: mốc CHƯA CÓ (cần chỉ số đầu)" in sp
    assert "nước 15.000đ/khối (theo đồng hồ" in sp
    kq = _tool_kq(bedrock)
    assert kq["chi_so_dau_da_nhap"]["dien"] == 245 and kq["chi_so_dau_da_nhap"]["nuoc"] is None
    assert kq["moc_ky_truoc"] == {"dien": 245, "nuoc": None} and kq["nuoc_tinh_theo"].startswith("khoi")
    assert kq["hoa_don_du_kien_ky_nay"]["tinh_duoc"] is False


def test_xem_phong_thay_ban_nhap_chi_so_dau_chua_duyet(ctx):
    """Chủ trọ đã nhắn chỉ số đầu nước nhưng chưa duyệt → agent phải thấy và nhắc duyệt, không hỏi lại."""
    app, bedrock = ctx
    tok = _nha_tro_nuoc_theo_khoi(app, bedrock)
    bedrock.them(goi_tool("cap_nhat_phong", {"phong": "P2", "chi_so_dau_nuoc": 20}), tra_loi("Đã tạo bản nháp."))
    call(app, "POST", "/api/chat", {"text": "nước đầu phòng 2 là 20"}, tok)
    bedrock.them(goi_tool("xem_phong", {"phong": "P2"}), tra_loi("Chỉ số đầu nước 20 đang chờ duyệt."))
    call(app, "POST", "/api/chat", {"text": "có rồi mà"}, tok)
    kq = _tool_kq(bedrock)
    assert any("P2" in m for m in kq["ban_nhap_dang_cho_cua_phong"])
    assert "CHƯA có hiệu lực (1)" in _system(bedrock, -2)


def test_state_tra_moc_null_va_hoa_don_du_kien(ctx):
    app, bedrock = ctx
    tok = _nha_tro_nuoc_theo_khoi(app, bedrock)
    _, s = call(app, "GET", "/api/state", token=tok)
    p2 = next(p for p in s["phong"] if p["ma"] == "P2")
    assert p2["chi_so_truoc"] == {"dien": 245, "nuoc": None}  # null = chưa có, KHÔNG phải 0
    assert p2["du_kien"]["tinh_duoc"] is False and p2["du_kien"]["ly_do"]
    # nhà trọ có dữ liệu: đủ chỉ số thì có hóa đơn dự kiến đầy đủ các khoản
    tok2 = tai_khoan_thu(app)
    bedrock.them(goi_tool("ghi_chi_so", {"phong": "P1", "loai": "dien", "gia_tri": 1450}), tra_loi("ok"))
    call(app, "POST", "/api/chat", {"text": "điện phòng 1 là 1450"}, tok2)
    duyet_het(app, tok2)
    _, s = call(app, "GET", "/api/state", token=tok2)
    dk = next(p for p in s["phong"] if p["ma"] == "P1")["du_kien"]
    assert dk["tinh_duoc"] and [x["mo_ta"].split(" (")[0] for x in dk["dong"]][:4] == ["Tiền phòng", "Điện", "Nước", "Wifi"]


def test_nho_viec_da_lam_luot_truoc(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(goi_tool("tra_cuu_cong_no", {}), tra_loi("P2 và P5 còn nợ."), tra_loi("Là 2 phòng ạ."))
    _, r = call(app, "POST", "/api/chat", {"text": "ai còn nợ"}, tok)
    call(app, "POST", "/api/chat", {"text": "vậy tổng mấy phòng", "phien": r["phien"]}, tok)
    msgs = bedrock.calls[-1]["messages"]
    tl_truoc = msgs[-2]["content"][0]["text"]  # câu trả lời lượt trước, gửi lại kèm ghi chú
    assert tl_truoc.startswith("P2 và P5 còn nợ.") and "Việc đã làm lượt này: tra công nợ: 2 khoản" in tl_truoc
    _, p = call(app, "GET", f"/api/phien/{r['phien']}", token=tok)
    assert all("Việc đã làm" not in t["text"] for t in p["tin"])  # giao diện không thấy ghi chú nội bộ
    assert all("viec" not in t for t in p["tin"])


def test_xem_phong_tra_ve_lich_su_va_hoa_don(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(goi_tool("xem_phong", {"phong": "P5"}), tra_loi("P5 còn thiếu 500.000đ."))
    call(app, "POST", "/api/chat", {"text": "phòng 5 thế nào"}, tok)
    kq = _tool_kq(bedrock)
    assert kq["ten_nguoi_thue"] == "Võ Thị Em" and len(kq["lich_su_chi_so_da_duyet"]) == 2
    assert kq["hoa_don"][0]["con_lai"] == 500_000 and kq["chi_so_ky_nay"]["dien"] is None


def test_xem_hoa_don_ky_ban_nhap_giao_dich(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(goi_tool("xem_hoa_don_ky", {"ky": "2099-01"}), goi_tool("xem_ban_nhap", {}),
                 goi_tool("xem_giao_dich", {"chi_chua_khop": True}), tra_loi("ok"))
    call(app, "POST", "/api/chat", {"text": "tổng hợp giúp"}, tok)
    hd, nhap, gd = [c["messages"][-1]["content"][0]["toolResult"]["content"][0]["json"] for c in bedrock.calls[1:]]
    assert hd["ky"] == hd["cac_ky_co_hoa_don"][-1] and len(hd["hoa_don"]) == 6  # kỳ chưa có → kỳ gần nhất
    assert nhap["so_ban_nhap"] == 0 and gd["so_giao_dich"] == 0


def test_khong_lo_ghi_chu_noi_bo(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(tra_loi("Theo SỔ TRỌ HIỆN TẠI thì P2 nợ."), tra_loi("Dạ, P2 còn nợ ạ."))
    _, r = call(app, "POST", "/api/chat", {"text": "ai nợ"}, tok)
    assert r["tra_loi"] == "Dạ, P2 còn nợ ạ."  # còn lộ → nhờ mô hình viết lại (không tool)
    assert "toolConfig" not in bedrock.calls[-1]


def test_chep_duoi_viec_da_lam_thi_chi_cat_duoi(ctx):
    """Lỗi thật 30/11: mô hình chép đuôi '(Việc đã làm lượt này: …)' → cả câu trả lời bị thay bằng 'Em chưa làm được'."""
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(tra_loi("P2 chưa có chỉ số điện kỳ này, anh gửi số mới giúp em.\n\n"
                         "(Việc đã làm lượt này: xem_phong(P2) → chưa có chỉ số; lap_hoa_don: lỗi)"))
    n = len(bedrock.calls)
    _, r = call(app, "POST", "/api/chat", {"text": "lập hóa đơn thanh toán phòng 2"}, tok)
    assert r["tra_loi"] == "P2 chưa có chỉ số điện kỳ này, anh gửi số mới giúp em."
    assert len(bedrock.calls) == n + 1  # không tốn thêm lượt gọi viết lại


def test_viet_lai_van_lo_thi_dung_cau_du_phong(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(tra_loi("Em đã gọi lap_hoa_don rồi."), tra_loi("Vẫn là lap_hoa_don."))
    _, r = call(app, "POST", "/api/chat", {"text": "hóa đơn p2"}, tok)
    assert "lap_hoa_don" not in r["tra_loi"] and "chưa làm được" in r["tra_loi"]


def test_hua_se_ghi_ma_khong_goi_tool_thi_bi_bat_lam(ctx):
    """Lỗi thật 30/11: 'Tôi sẽ ghi lại và lập hóa đơn ngay' nhưng không gọi tool → số 456/34 không được ghi."""
    app, bedrock = ctx
    tok = _nha_tro_nuoc_theo_khoi(app, bedrock)
    bedrock.them(goi_tool("cap_nhat_phong", {"phong": "P2", "chi_so_dau_nuoc": 15}), tra_loi("ok"))
    call(app, "POST", "/api/chat", {"text": "nước đầu phòng 2 là 15"}, tok)
    duyet_het(app, tok)
    bedrock.them(
        tra_loi("Bạn vừa cho biết điện mới 456, nước mới 34. Tôi sẽ ghi lại và lập hóa đơn ngay."),  # hứa suông
        goi_tool("ghi_chi_so", {"phong": "P2", "loai": "dien", "gia_tri": 456}),
        goi_tool("ghi_chi_so", {"phong": "P2", "loai": "nuoc", "gia_tri": 34}),
        tra_loi("Đã tạo 2 bản nháp chỉ số cho P2, anh duyệt giúp em."),
    )
    _, r = call(app, "POST", "/api/chat", {"text": "phòng 2 điện mới 456, nước mới 34"}, tok)
    assert sorted((n["payload"]["loai"], n["payload"]["gia_tri"]) for n in r["ban_nhap"]) == [("dien", 456), ("nuoc", 34)]
    nhac = bedrock.calls[-3]["messages"][-1]["content"][0]["text"]
    assert nhac.startswith("(Hệ thống") and "lượt trước" in nhac


def test_khong_tao_nhap_chi_so_trung(ctx):
    """Lỗi thật benchmark 30/11: xin hóa đơn sau khi duyệt → mô hình ghi lại đúng số đã duyệt."""
    app, bedrock = ctx
    tok = _nha_tro_nuoc_theo_khoi(app, bedrock)
    bedrock.them(goi_tool("cap_nhat_phong", {"phong": "P2", "chi_so_dau_nuoc": 15}), tra_loi("ok"),
                 goi_tool("ghi_chi_so", {"phong": "P2", "loai": "dien", "gia_tri": 456}), tra_loi("ok"),
                 goi_tool("ghi_chi_so", {"phong": "P2", "loai": "dien", "gia_tri": 456}), tra_loi("ok"))
    call(app, "POST", "/api/chat", {"text": "nước đầu phòng 2 là 15"}, tok)
    duyet_het(app, tok)
    call(app, "POST", "/api/chat", {"text": "điện phòng 2 là 456"}, tok)
    _, r = call(app, "POST", "/api/chat", {"text": "điện phòng 2 là 456"}, tok)  # nháp đang chờ → không tạo thêm
    assert r["ban_nhap"] == [] and "chờ duyệt" in _tool_kq(bedrock)["loi"]
    duyet_het(app, tok)
    bedrock.them(goi_tool("ghi_chi_so", {"phong": "P2", "loai": "dien", "gia_tri": 456}), tra_loi("ok"))
    _, r = call(app, "POST", "/api/chat", {"text": "xin hóa đơn phòng 2"}, tok)  # đã duyệt → không ghi lại
    assert r["ban_nhap"] == [] and "đã được ghi" in _tool_kq(bedrock)["loi"]

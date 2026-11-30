"""Agent thấy dữ liệu thật (sổ trọ trong system prompt + tool tra cứu) và nhớ việc đã làm giữa các lượt."""

from tests.fakes import goi_tool, tra_loi
from tests.tro_giup import call, tai_khoan_thu


def _system(bedrock, i=-1):
    return bedrock.calls[i]["system"][0]["text"]


def test_system_prompt_co_so_tro_hien_tai(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(tra_loi("Dạ, P2 chưa chốt số ạ."))
    call(app, "POST", "/api/chat", {"text": "phòng 2 chốt số chưa"}, tok)
    sp = _system(bedrock)
    assert "SỔ TRỌ HIỆN TẠI" in sp
    assert "P2: Trần Thị Bình" in sp and "kỳ trước 12180" in sp and "kỳ này CHƯA chốt" in sp
    assert "còn nợ 2.873.000đ" in sp  # nợ từng phòng, không bắt mô hình tự cộng
    assert "Bản nháp đang chờ chủ trọ duyệt (0)" in sp


def test_so_tro_cap_nhat_theo_ban_nhap_moi(ctx):
    """Lượt sau phải thấy bản nháp lượt trước tạo ra (lỗi cũ: agent không biết gì đang chờ duyệt)."""
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(goi_tool("them_dieu_chinh", {"phong": "P4", "mo_ta": "Bóng đèn", "so_tien": -150000}),
                 tra_loi("Đã tạo bản nháp trừ 150.000đ cho P4."), tra_loi("Còn 1 bản nháp."))
    call(app, "POST", "/api/chat", {"text": "trừ phòng 4 150k tiền bóng đèn"}, tok)
    call(app, "POST", "/api/chat", {"text": "còn gì chưa duyệt không"}, tok)
    sp = _system(bedrock)
    assert "Bản nháp đang chờ chủ trọ duyệt (1)" in sp and "P4" in sp and "150.000đ" in sp


def test_nho_viec_da_lam_luot_truoc(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(goi_tool("tra_cuu_cong_no", {}), tra_loi("P2 và P5 còn nợ."), tra_loi("Là 2 phòng ạ."))
    call(app, "POST", "/api/chat", {"text": "ai còn nợ"}, tok)
    call(app, "POST", "/api/chat", {"text": "vậy tổng mấy phòng"}, tok)
    msgs = bedrock.calls[-1]["messages"]
    tl_truoc = msgs[-2]["content"][0]["text"]  # câu trả lời lượt trước, gửi lại kèm ghi chú
    assert tl_truoc.startswith("P2 và P5 còn nợ.") and "Việc đã làm lượt này: tra công nợ: 2 khoản" in tl_truoc
    # giao diện không thấy ghi chú nội bộ
    _, s = call(app, "GET", "/api/state", token=tok)
    assert all("Việc đã làm" not in t["text"] for t in s["chat"])


def test_xem_phong_tra_ve_lich_su_va_hoa_don(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(goi_tool("xem_phong", {"phong": "P5"}), tra_loi("P5 còn thiếu 500.000đ."))
    call(app, "POST", "/api/chat", {"text": "phòng 5 thế nào"}, tok)
    kq = bedrock.calls[-1]["messages"][-1]["content"][0]["toolResult"]["content"][0]["json"]
    assert kq["ten_nguoi_thue"] == "Võ Thị Em" and len(kq["lich_su_chi_so_da_duyet"]) == 2
    assert kq["hoa_don"][0]["con_lai"] == 500_000 and kq["chi_so_dien_ky_nay"] is None


def test_xem_hoa_don_ky_ban_nhap_giao_dich(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(goi_tool("xem_hoa_don_ky", {"ky": "2099-01"}), goi_tool("xem_ban_nhap", {}),
                 goi_tool("xem_giao_dich", {"chi_chua_khop": True}), tra_loi("ok"))
    call(app, "POST", "/api/chat", {"text": "tổng hợp giúp"}, tok)
    kqs = [c["messages"][-1]["content"][0]["toolResult"]["content"][0]["json"] for c in bedrock.calls[1:]]
    hd, nhap, gd = kqs
    assert hd["ky"] == hd["cac_ky_co_hoa_don"][-1] and len(hd["hoa_don"]) == 6  # kỳ chưa có → kỳ gần nhất
    assert nhap["so_ban_nhap"] == 0 and gd["so_giao_dich"] == 0


def test_khong_lo_ghi_chu_noi_bo(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(tra_loi("Theo SỔ TRỌ HIỆN TẠI thì P2 nợ."))
    _, r = call(app, "POST", "/api/chat", {"text": "ai nợ"}, tok)
    assert "SỔ TRỌ" not in r["tra_loi"]

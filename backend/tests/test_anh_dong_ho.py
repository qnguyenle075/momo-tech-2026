"""Ảnh đồng hồ trong chat: chụp lại, số vô lý, ghép ảnh với phòng."""

from tests.fakes import doc_dong_ho, goi_tool, tra_loi
from tests.tro_giup import call, tai_khoan_thu


def test_anh_mo_yeu_cau_chup_lai_khong_tao_nhap(ctx):
    """Yêu cầu của đội: ảnh mờ thì yêu cầu chụp lại, không đoán số."""
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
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
    tok = tai_khoan_thu(app)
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


def test_chi_so_giam_co_canh_bao(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(goi_tool("ghi_chi_so", {"phong": "P1", "loai": "dien", "gia_tri": 5}), tra_loi("ok"))
    _, r = call(app, "POST", "/api/chat", {"text": "điện phòng 1 là 5"}, tok)
    # Số giảm thì không lập được hóa đơn → không tạo nháp, báo lại cho mô hình hỏi chủ trọ
    assert r["ban_nhap"] == []
    assert "NHỎ HƠN" in bedrock.calls[-1]["messages"][-1]["content"][0]["toolResult"]["content"][0]["json"]["loi"]


def test_khong_doc_anh_cua_nha_tro_khac(ctx):
    app, _ = ctx
    tok = tai_khoan_thu(app)
    st, _ = call(app, "POST", "/api/chat", {"text": "x", "anh": ["nha-tro-khac/anh/1.jpg"]}, tok)
    assert st == 403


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
    tok = tai_khoan_thu(app)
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
    tok = tai_khoan_thu(app)
    _, up = call(app, "POST", "/api/upload-url", {"content_type": "image/jpeg"}, tok)
    bedrock.them(*doc_dong_ho(11718, 111718), tra_loi("Có phải 11718 không ạ?"))
    call(app, "POST", "/api/chat", {"text": "phòng 3", "anh": [up["key"]]}, tok)
    mo_ta = bedrock.calls[3]["messages"][-1]["content"][0]["text"]
    assert "11718" in mo_ta and "111718" not in mo_ta  # kỳ trước P3 = 11630 → 111718 vô lý, bị loại


def test_lich_su_luu_ma_anh_de_mo_lai_van_thay_anh(ctx):
    """Mở lại cuộc trò chuyện: tin của chủ trọ có khóa ảnh (giao diện hiện ảnh thật thay vì "(kèm 1 ảnh)")."""
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    _, up = call(app, "POST", "/api/upload-url", {"content_type": "image/jpeg"}, tok)
    bedrock.them(*doc_dong_ho(4123, 412), tra_loi("Ảnh phòng 1 bị mờ, anh chụp lại giúp em nhé."))
    st, r = call(app, "POST", "/api/chat", {"text": "phòng 1", "anh": [up["key"]]}, tok)
    assert st == 200 and r["phien"]
    st, p = call(app, "GET", f"/api/phien/{r['phien']}", token=tok)
    assert st == 200 and p["tin"][0]["anh"] == [up["key"]]
    st, x = call(app, "GET", "/api/anh", token=tok, q={"key": up["key"]})
    assert st == 200 and x["url"]  # ảnh xem được bằng link tạm

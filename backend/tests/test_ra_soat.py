"""Các lỗi logic tìm ra khi rà soát toàn bộ hệ thống 30/11 — mỗi test dựng lại đúng tình huống gây lỗi."""

import pytest

from app import ky as K
from app.seed import dung_kich_ban
from app.service import LoiNghiepVu, Service
from app.store import MemoryStore
from tests.tro_giup import call, tai_khoan_thu


@pytest.fixture
def svc():
    s = Service(MemoryStore())
    dung_kich_ban(s, "ct1", "co_du_lieu")
    return s


def _moc(svc, ma, loai="dien"):
    return svc.moc_truoc("ct1", svc.ky_hien_tai(), ma, loai)


def _chot_va_lap(svc, ma, them=80):
    svc.duyet_nhap("ct1", svc.de_xuat_chi_so("ct1", ma, "dien", _moc(svc, ma) + them)["id"])
    svc.duyet_nhap("ct1", svc.de_xuat_lap_hoa_don("ct1", phongs=[ma])["id"])
    return svc.hoa_don("ct1", svc.ky_hien_tai(), ma)


# ---------- kỳ ----------

@pytest.mark.parametrize("ky", ["11/2026", "2026-13", "abc"])
def test_ky_sai_dang_bi_tu_choi(svc, ky):
    with pytest.raises(LoiNghiepVu, match="không hợp lệ"):
        svc.de_xuat_chi_so("ct1", "P2", "dien", _moc(svc, "P2") + 50, ky=ky)


def test_ky_tuong_lai_bi_tu_choi(svc):
    with pytest.raises(LoiNghiepVu, match="chưa tới"):
        svc.de_xuat_dieu_chinh("ct1", "P2", "x", 10_000, ky=K.ky_sau(svc.thang_lich()))


# ---------- chỉ số ----------

def test_chi_so_dau_dang_cho_van_ghi_duoc_so_moi(svc):
    """Luật 15 của agent: chủ trọ cho cả chỉ số đầu và số mới → tạo CẢ HAI bản nháp (trước đây bị chặn)."""
    svc.luu_phong("ct1", {**svc.phong("ct1", "P6"), "chi_so_dau": {"dien": None, "nuoc": None}})
    for k in (K.ky_truoc(svc.ky_hien_tai()), K.ky_truoc(K.ky_truoc(svc.ky_hien_tai()))):
        svc.s.delete("CT#ct1", f"CHISO#{k}#P6#dien")
    dau = svc.de_xuat_cap_nhat_phong("ct1", "P6", {"chi_so_dau_dien": 245})
    moi = svc.de_xuat_chi_so("ct1", "P6", "dien", 456)
    assert "245 → 456" in moi["mo_ta"] and moi["canh_bao"][0]["ma"] == "CHO_CHI_SO_DAU"
    assert moi["phu_thuoc"] == [dau["id"]]
    svc.duyet_nhap("ct1", moi["id"])  # 02/12: duyệt số mới = duyệt luôn chỉ số đầu trước (trước đây báo lỗi sai thứ tự)
    assert svc.chi_so("ct1", svc.ky_hien_tai(), "P6", "dien") == 456
    assert svc.phong("ct1", "P6")["chi_so_dau"]["dien"] == 245 and svc.nhaps("ct1") == []
    assert svc.duyet_nhap("ct1", dau["id"])["da_duyet_truoc"]  # "Duyệt tất cả" bấm tới bản đã duyệt kèm: không lỗi


def test_so_khac_cho_cung_o_thay_ban_nhap_cu(svc):
    m = _moc(svc, "P2")
    svc.de_xuat_chi_so("ct1", "P2", "dien", m + 50)
    svc.de_xuat_chi_so("ct1", "P2", "dien", m + 60)
    nhaps = [n for n in svc.nhaps("ct1") if n["loai"] == "ghi_chi_so"]
    assert [n["payload"]["gia_tri"] for n in nhaps] == [m + 60]


# ---------- hóa đơn ----------

def test_lap_hoa_don_rieng_mot_phong(svc):
    for ma in ("P2", "P3"):
        svc.duyet_nhap("ct1", svc.de_xuat_chi_so("ct1", ma, "dien", _moc(svc, ma) + 80)["id"])
    d = svc.de_xuat_lap_hoa_don("ct1", phongs=["phòng 2"])
    assert [x["ma"] for x in d["payload"]["xem_truoc"]] == ["P2"]
    svc.duyet_nhap("ct1", d["id"])
    ky = svc.ky_hien_tai()
    assert svc.hoa_don("ct1", ky, "P2") and svc.hoa_don("ct1", ky, "P3") is None


def test_lap_lai_khong_tao_nhap_va_khong_dung_hoa_don_da_thu(svc):
    hd = _chot_va_lap(svc, "P2")
    with pytest.raises(LoiNghiepVu, match="đã lập rồi"):
        svc.de_xuat_lap_hoa_don("ct1", phongs=["P2"])
    svc.ghi_thu("ct1", hd["ma_hd"], hd["tong"])
    # dữ liệu đổi sau khi thu đủ → không ghi đè hóa đơn đã thu
    svc.duyet_nhap("ct1", svc.de_xuat_cap_nhat_phong("ct1", "P2", {"so_nguoi": 3})["id"])
    with pytest.raises(LoiNghiepVu, match="đã thu đủ"):
        svc.de_xuat_lap_hoa_don("ct1", phongs=["P2"])
    assert svc.hoa_don("ct1", svc.ky_hien_tai(), "P2")["tong"] == hd["tong"]


def test_hai_nhap_lap_hoa_don_cung_ky_bi_chan(svc):
    svc.duyet_nhap("ct1", svc.de_xuat_chi_so("ct1", "P2", "dien", _moc(svc, "P2") + 80)["id"])
    svc.de_xuat_lap_hoa_don("ct1")
    with pytest.raises(LoiNghiepVu, match="chờ duyệt"):
        svc.de_xuat_lap_hoa_don("ct1")


def test_dieu_chinh_vao_hoa_don_ky_nay_da_thu_chuyen_sang_thang_sau(svc):
    """Trước đây: khoản trừ được lưu nhưng hóa đơn đã thu không tính lại → mất tiền âm thầm."""
    hd = _chot_va_lap(svc, "P2")
    svc.ghi_thu("ct1", hd["ma_hd"], hd["tong"])
    d = svc.de_xuat_dieu_chinh("ct1", "P2", "Hoàn tiền điện", -100_000)
    ky_sau = K.ky_sau(svc.ky_hien_tai())
    assert d["payload"]["ky"] == ky_sau and d["canh_bao"][0]["ma"] == "CHUYEN_KY"
    svc.duyet_nhap("ct1", d["id"])
    assert svc.dieu_chinhs("ct1", ky_sau, "P2")[0]["so_tien"] == -100_000


def test_thu_tien_mat_hai_lan_bi_chan(svc):
    hd = _chot_va_lap(svc, "P2")
    svc.ghi_thu("ct1", hd["ma_hd"], hd["tong"])
    with pytest.raises(LoiNghiepVu, match="đã thu đủ"):
        svc.ghi_thu("ct1", hd["ma_hd"], hd["tong"])


def test_duyet_dong_thoi_chi_ap_dung_mot_lan(svc):
    d = svc.de_xuat_dieu_chinh("ct1", "P2", "Tiền xe", 100_000)
    svc.s.put_if_absent("CT#ct1", f"DUYET#{d['id']}", {"luc": "x"})  # yêu cầu kia đang duyệt
    with pytest.raises(LoiNghiepVu, match="đang được duyệt"):
        svc.duyet_nhap("ct1", d["id"])
    assert svc.dieu_chinhs("ct1", svc.ky_hien_tai(), "P2") == []


# ---------- hiệu năng: một yêu cầu chỉ đọc chỉ số 1 lần ----------

class DemStore(MemoryStore):
    def __init__(self):
        super().__init__()
        self.so_get = 0

    def get(self, pk, sk):
        self.so_get += 1
        return super().get(pk, sk)


def test_state_khong_doc_chi_so_tung_ky():
    store = DemStore()
    svc = Service(store)
    dung_kich_ban(svc, "ct1", "co_du_lieu")
    store.so_get = 0
    with svc.phien():
        for r in svc.phongs("ct1"):
            for loai in ("dien", "nuoc"):
                svc.moc_truoc("ct1", svc.ky_hien_tai(), r["ma"], loai)
    assert store.so_get <= 20  # trước đây: mỗi phòng dò 24 kỳ × 2 loại ≈ 300 lượt đọc


def test_cache_bo_khi_ghi_chi_so(svc):
    with svc.phien():
        m = _moc(svc, "P2")
        svc.duyet_nhap("ct1", svc.de_xuat_chi_so("ct1", "P2", "dien", m + 70)["id"])
        assert svc.chi_so("ct1", svc.ky_hien_tai(), "P2", "dien") == m + 70


# ---------- API chủ trọ tự gõ số (không qua AI) ----------

def test_go_chi_so_khong_qua_ai(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    _, s = call(app, "GET", "/api/state", token=tok)
    moc = s["phong"][1]["chi_so_truoc"]["dien"]
    st, r = call(app, "POST", "/api/chi-so", {"phong": "P2", "loai": "dien", "gia_tri": moc + 60}, tok)
    assert st == 200 and r["da_ghi"] and bedrock.calls == []
    _, s = call(app, "GET", "/api/state", token=tok)
    assert s["phong"][1]["chi_so"]["dien"] == moc + 60 and s["ban_nhap"] == []
    # tăng đột biến → để bản nháp cho chủ trọ xem lại, không áp dụng luôn
    st, r = call(app, "POST", "/api/chi-so", {"phong": "P3", "loai": "dien", "gia_tri": s["phong"][2]["chi_so_truoc"]["dien"] + 5000}, tok)
    assert st == 200 and not r["da_ghi"] and "cao bất thường" in r["thong_bao"]
    # số giảm → lỗi rõ ràng
    st, r = call(app, "POST", "/api/chi-so", {"phong": "P4", "loai": "dien", "gia_tri": 1}, tok)
    assert st == 400 and "NHỎ HƠN" in r["loi"]


def test_ghi_chu_lich_su_khong_chua_ten_ham(ctx):
    from tests.fakes import goi_tool, tra_loi

    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(goi_tool("lap_hoa_don", {"phong": ["P2"]}), tra_loi("P2 chưa có số điện kỳ này ạ."))
    call(app, "POST", "/api/chat", {"text": "lập hóa đơn phòng 2"}, tok)
    _, r = call(app, "GET", "/api/phien", token=tok)
    viec = app.store.get(f"CT#{_ct(tok)}", f"PHIEN#{r['phien'][0]['id']}")["tin"][-1]["viec"]
    assert viec and "lap_hoa_don" not in viec[0] and viec[0].startswith("lập hóa đơn: KHÔNG làm được")


def _ct(tok):
    from app import auth

    return auth.doc_token(tok)


# ---------- lỗi benchmark Bedrock thật 30/11 (vòng 2) ----------

def test_bao_mo_hinh_ban_nhap_da_duyet(ctx):
    """Chủ trọ duyệt trên giao diện giữa 2 lượt → tin nhắn mới phải báo 'ĐÃ DUYỆT', mô hình không bảo 'duyệt trước đi'."""
    from tests.fakes import goi_tool, tra_loi
    from tests.tro_giup import duyet_het

    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    _, s = call(app, "GET", "/api/state", token=tok)
    moc = s["phong"][1]["chi_so_truoc"]["dien"]
    bedrock.them(goi_tool("ghi_chi_so", {"phong": "P2", "loai": "dien", "gia_tri": moc + 50}), tra_loi("Đã tạo bản nháp."))
    _, r1 = call(app, "POST", "/api/chat", {"text": f"điện phòng 2 mới {moc + 50}"}, tok)
    ph = r1["phien"]
    duyet_het(app, tok)
    bedrock.them(tra_loi("ok"), tra_loi("ok"))
    call(app, "POST", "/api/chat", {"text": "xin hóa đơn phòng 2", "phien": ph}, tok)
    gui = bedrock.calls[-1]["messages"][-1]["content"][0]["text"]
    assert "ĐÃ DUYỆT Điện P2" in gui and gui.endswith("xin hóa đơn phòng 2")
    call(app, "POST", "/api/chat", {"text": "cảm ơn", "phien": ph}, tok)  # chỉ báo một lần
    assert "ĐÃ DUYỆT" not in bedrock.calls[-1]["messages"][-1]["content"][0]["text"]
    lich_su = app.store.get(f"CT#{_ct(tok)}", f"PHIEN#{ph}")["tin"]
    assert not any("Cập nhật từ lượt trước" in t["text"] for t in lich_su)  # không lưu ghi chú vào lịch sử


def test_bi_bo_loc_chan_thi_dung_tin_mau_cua_code(ctx):
    from tests.fakes import goi_tool, tra_loi

    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    chan = "The generated text has been blocked by our content filters."
    bedrock.them(goi_tool("xem_hoa_don", {"phong": "P5"}), tra_loi(chan), tra_loi(chan))
    _, r = call(app, "POST", "/api/chat", {"text": "soạn tin nhắc phòng 5 đóng tiền"}, tok)
    assert "blocked" not in r["tra_loi"] and "500.000đ" in r["tra_loi"] and "/hoa-don?t=" in r["tra_loi"]
    assert "bộ lọc" in bedrock.calls[-1]["messages"][-1]["content"][0]["text"]  # có thử lại 1 lần


# ---------- phí theo số lượng (gửi xe theo số chiếc) ----------

def test_them_phi_gui_xe_va_khai_so_xe(svc):
    from billing import tinh_hoa_don  # noqa: F401  (tiền vẫn do billing tính)

    svc.duyet_nhap("ct1", svc.de_xuat_sua_bang_gia("ct1", {"bo_phi": ["gửi xe"]})["id"])
    d = svc.de_xuat_sua_bang_gia("ct1", {"phi": [{"ten": "Xe máy", "so_tien": 120_000, "tinh_theo": "so_luong"}]})
    assert "thêm phí Xe máy 120.000đ/chiếc" in d["mo_ta"] and d["canh_bao"][0]["ma"] == "KHAI_SO_LUONG"
    svc.duyet_nhap("ct1", d["id"])
    with pytest.raises(LoiNghiepVu, match="chưa có khoản phí"):
        svc.de_xuat_cap_nhat_phong("ct1", "P2", {"so_luong_phi": [{"ten": "điều hòa", "so_luong": 1}]})
    svc.duyet_nhap("ct1", svc.de_xuat_cap_nhat_phong("ct1", "P2", {"so_luong_phi": [{"ten": "xe may", "so_luong": 3}]})["id"])
    assert svc.phong("ct1", "P2")["so_luong_phi"]["Xe máy"] == 3
    hd = _chot_va_lap(svc, "P2")
    assert any(x["mo_ta"] == "Xe máy (3 chiếc)" and x["thanh_tien"] == 360_000 for x in hd["dong"])


def test_lap_hoa_don_nhac_phong_chua_khai_so_xe(svc):
    phong = svc.phong("ct1", "P2")
    phong.pop("so_luong_phi", None)
    svc.luu_phong("ct1", phong)
    svc.duyet_nhap("ct1", svc.de_xuat_chi_so("ct1", "P2", "dien", _moc(svc, "P2") + 80)["id"])
    d = svc.de_xuat_lap_hoa_don("ct1", phongs=["P2"])
    assert any(c["ma"] == "CHUA_KHAI_SO_LUONG" and "Gửi xe" in c["thong_diep"] for c in d["canh_bao"])


def test_sua_gia_phi_giu_so_luong_da_khai(svc):
    svc.duyet_nhap("ct1", svc.de_xuat_sua_bang_gia("ct1", {"phi": [{"ten": "gửi xe", "so_tien": 150_000, "tinh_theo": "so_luong"}]})["id"])
    phi = [f for f in svc.profile("ct1")["bang_gia"]["phi_co_dinh"] if f["tinh_theo"] == "so_luong"]
    assert phi == [{"ten": "Gửi xe", "so_tien": 150_000, "tinh_theo": "so_luong", "theo_nguoi": False, "don_vi": "chiếc"}]
    hd = _chot_va_lap(svc, "P1")
    assert any(x["mo_ta"] == "Gửi xe (2 chiếc)" and x["thanh_tien"] == 300_000 for x in hd["dong"])


def test_so_tro_cho_ai_thay_so_xe(ctx):
    from tests.fakes import tra_loi

    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(tra_loi("ok"))
    call(app, "POST", "/api/chat", {"text": "phòng 1 mấy xe"}, tok)
    sp = bedrock.calls[-1]["system"][0]["text"]
    assert "Gửi xe 100.000đ/chiếc (nhân số lượng khai riêng từng phòng)" in sp and "Gửi xe: 2 chiếc" in sp


# ---------- đơn vị phí do chủ trọ tự đặt: code suy cách tính từ ĐƠN VỊ, không tin tinh_theo mô hình điền ----------

@pytest.mark.parametrize("don_vi, tinh_theo, theo_moi, dv_luu", [
    ("người", None, "nguoi", None),
    ("mỗi người/tháng", "phong", "nguoi", None),   # mô hình điền nhầm tinh_theo → đơn vị thắng
    ("đầu người", None, "nguoi", None),
    ("phòng", "so_luong", "phong", None),
    ("tháng", None, "phong", None),
    ("chiếc", "phong", "so_luong", "chiếc"),        # lỗi hay gặp: gửi xe bị tính cố định theo phòng
    ("mỗi xe", None, "so_luong", "xe"),
    ("cái", None, "so_luong", "cái"),
    ("con", None, "so_luong", "con"),
    (None, "nguoi", "nguoi", None),                 # không có đơn vị → theo tinh_theo
    (None, None, "phong", None),
])
def test_don_vi_quyet_dinh_cach_tinh(don_vi, tinh_theo, theo_moi, dv_luu):
    from app.service import chuan_hoa_phi

    f = chuan_hoa_phi({"ten": "X", "so_tien": 1000, "don_vi": don_vi, "tinh_theo": tinh_theo})
    assert (f["tinh_theo"], f["don_vi"]) == (theo_moi, dv_luu)


def test_khop_ten_phi_theo_tu_khong_nham_xe_dap(svc):
    svc.duyet_nhap("ct1", svc.de_xuat_sua_bang_gia("ct1", {"bo_phi": ["Gửi xe"], "phi": [
        {"ten": "Gửi xe máy", "so_tien": 100_000, "don_vi": "chiếc"},
        {"ten": "Gửi xe đạp", "so_tien": 50_000, "don_vi": "chiếc"},
        {"ten": "Máy lạnh", "so_tien": 200_000, "don_vi": "cái"}]})["id"])
    assert svc._phi_theo_so_luong("ct1", "xe máy")["ten"] == "Gửi xe máy"
    assert svc._phi_theo_so_luong("ct1", "XE DAP")["ten"] == "Gửi xe đạp"
    assert svc._phi_theo_so_luong("ct1", "điều hòa máy lạnh")["ten"] == "Máy lạnh"
    with pytest.raises(LoiNghiepVu, match="khớp nhiều"):
        svc._phi_theo_so_luong("ct1", "xe")  # mơ hồ → hỏi lại, không đoán
    d = svc.de_xuat_cap_nhat_phong("ct1", "P3", {"so_luong_phi": [{"ten": "xe máy", "so_luong": 1}, {"ten": "xe đạp", "so_luong": 2}]})
    svc.duyet_nhap("ct1", d["id"])
    hd = _chot_va_lap(svc, "P3")
    dong = {x["mo_ta"]: x["thanh_tien"] for x in hd["dong"]}
    assert dong["Gửi xe máy (1 chiếc)"] == 100_000 and dong["Gửi xe đạp (2 chiếc)"] == 100_000
    assert not any(k.startswith("Máy lạnh") for k in dong)  # chưa khai = 0 → không có dòng


# ---------- benchmark Bedrock thật 30/11 (vòng 3) ----------

def test_noi_suong_sau_khi_nhac_thi_ep_goi_tool(ctx):
    """'nước nữa, 34' → mô hình nói 'Đã tạo bản nháp' mà không gọi tool, nhắc rồi vẫn vậy."""
    from tests.fakes import tra_loi

    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(tra_loi("Đã tạo bản nháp, chị bấm Duyệt."), tra_loi("Đã tạo bản nháp, chị bấm Duyệt."))
    _, r = call(app, "POST", "/api/chat", {"text": "nước nữa, 34"}, tok)
    assert bedrock.calls[-1]["toolConfig"].get("toolChoice") == {"any": {}}  # lần sau nhắc: bắt gọi tool
    assert "toolChoice" not in bedrock.calls[-2]["toolConfig"]
    assert "Đã tạo bản nháp" not in r["tra_loi"] and "chưa ghi được" in r["tra_loi"]  # không để câu bịa tới chủ trọ


def test_ly_do_chua_lap_hoa_don_noi_ro_dang_cho_duyet(svc):
    from app import ngu_canh

    m = _moc(svc, "P2")
    svc.de_xuat_chi_so("ct1", "P2", "dien", m + 70)
    dk = ngu_canh.du_kien_hoa_don(svc, "ct1", svc.ky_hien_tai(), "P2")
    assert "chờ chủ trọ duyệt" in dk["ly_do"] and str(m + 70) in dk["ly_do"]
    assert f"số mới kỳ này {m + 70} ĐANG CHỜ DUYỆT" in ngu_canh.anh_chup(svc, "ct1")
    with pytest.raises(LoiNghiepVu, match="chờ chủ trọ duyệt"):
        svc.de_xuat_lap_hoa_don("ct1", phongs=["P2"])


def test_xem_phong_co_luong_da_dung_tung_ky(svc):
    from app import ngu_canh

    ls = ngu_canh.xem_phong(svc, "ct1", "P2")["lich_su_chi_so_da_duyet"]
    thang_truoc = ls[0]
    assert thang_truoc["so_dien_da_dung"] == 58 and thang_truoc["chi_so_dong_ho_dien"] == 12180


@pytest.mark.parametrize("cau, thieu", [
    ("thêm tiền wifi 100k", ["Wifi"]),
    ("thêm tiền wifi 100k mỗi phòng", []),
    ("wifi 100k/phòng, rác 20k", ["Rác"]),
    ("rác 20k một người, wifi 100k", ["Wifi"]),
    ("thêm gửi xe máy 100k", []),  # "xe" đã là đơn vị đếm
    ("tăng giá điện lên 4k", []),   # không nhắc tên phí → không chặn
])
def test_phi_thieu_don_vi(cau, thieu):
    from app.agent import phi_thieu_don_vi

    phis = [{"ten": "Wifi", "so_tien": 1}, {"ten": "Rác", "so_tien": 1}, {"ten": "Gửi xe máy", "so_tien": 1}]
    assert phi_thieu_don_vi(phis, [cau]) == thieu or (thieu == [] and phi_thieu_don_vi(phis, [cau]) == [])


def test_hoi_lai_roi_tra_loi_don_vi_o_luot_sau(ctx):
    from tests.fakes import goi_tool, tra_loi

    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(goi_tool("sua_bang_gia", {"phi": [{"ten": "Wifi", "so_tien": 100000, "don_vi": "phòng"}]}),
                 tra_loi("Wifi 100k mỗi phòng hay mỗi người ạ?"))
    _, r = call(app, "POST", "/api/chat", {"text": "thêm tiền wifi 100k"}, tok)
    assert r["ban_nhap"] == []
    bedrock.them(goi_tool("sua_bang_gia", {"phi": [{"ten": "Wifi", "so_tien": 100000, "don_vi": "phòng"}]}), tra_loi("ok"))
    _, r = call(app, "POST", "/api/chat", {"text": "mỗi phòng"}, tok)
    assert r["ban_nhap"] and r["ban_nhap"][0]["loai"] == "bang_gia"


def test_ep_tool_xong_van_noi_da_tao_nhap_thi_chan(ctx):
    from tests.fakes import goi_tool, tra_loi

    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(tra_loi("Đã tạo bản nháp, chị bấm Duyệt."), goi_tool("xem_phong", {"phong": "P2"}),
                 tra_loi("Đã tạo bản nháp, chị bấm Duyệt."))
    _, r = call(app, "POST", "/api/chat", {"text": "nước nữa, 34"}, tok)
    assert "bấm Duyệt" not in r["tra_loi"] and "chưa ghi được" in r["tra_loi"]


def test_ly_do_liet_ke_moi_chi_so_thieu():
    """Nước theo đồng hồ: thiếu cả điện lẫn nước → báo cả hai; một số đang chờ duyệt → nói rõ từng loại."""
    from app import ngu_canh

    svc = Service(MemoryStore())
    ct = svc.tao_tai_khoan("chutro_x", "matkhau123", "x")
    svc.duyet_nhap(ct, svc.de_xuat_tao_nha_tro(ct, {"so_phong": 2, "gia_phong": 2_000_000, "don_gia_dien": 3_500,
                                                   "cach_tinh_nuoc": "theo_khoi", "don_gia_nuoc": 15_000})["id"])
    svc.duyet_nhap(ct, svc.de_xuat_cap_nhat_phong(ct, "P2", {"ten_nguoi_thue": "Trung", "chi_so_dau_dien": 245,
                                                             "chi_so_dau_nuoc": 15})["id"])
    ky = svc.ky_hien_tai()
    assert ngu_canh.du_kien_hoa_don(svc, ct, ky, "P2")["ly_do"] == "chưa có chỉ số điện và nước kỳ này"
    svc.de_xuat_chi_so(ct, "P2", "nuoc", 34)
    assert ngu_canh.du_kien_hoa_don(svc, ct, ky, "P2")["ly_do"] == (
        "chỉ số nước 34 đang chờ chủ trọ duyệt (vào Chờ duyệt bấm Duyệt); chưa có chỉ số điện kỳ này")


def test_tra_loi_trong_thi_hoi_lai_mot_lan(ctx):
    """Lỗi thật benchmark 30/11: mô hình chỉ có <thinking> rồi dừng → chủ trọ nhận 'Em chưa hiểu ý'."""
    from tests.fakes import tra_loi

    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(tra_loi("<thinking>phòng 2 chưa có chỉ số</thinking>"),
                 tra_loi("Phòng 2 chưa có chỉ số điện kỳ này, anh/chị gửi số mới giúp em."))
    _, r = call(app, "POST", "/api/chat", {"text": "lập hóa đơn thanh toán phòng 2"}, tok)
    assert r["tra_loi"].startswith("Phòng 2 chưa có chỉ số điện")
    assert "chưa trả lời gì" in bedrock.calls[-1]["messages"][-1]["content"][0]["text"]
    assert bedrock.calls[-1]["messages"][-2]["role"] == "assistant"  # vẫn xen kẽ user/assistant


def test_tin_assistant_rong_duoc_thay_truoc_khi_hoi_lai(ctx):
    from tests.fakes import tra_loi

    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    rong = {"output": {"message": {"role": "assistant", "content": []}}, "usage": {"inputTokens": 1, "outputTokens": 0}}
    bedrock.them(rong, tra_loi("Dạ ok ạ."))
    _, r = call(app, "POST", "/api/chat", {"text": "alo"}, tok)
    assert r["tra_loi"] == "Dạ ok ạ."
    assert bedrock.calls[-1]["messages"][-2] == {"role": "assistant", "content": [{"text": "(trống)"}]}


@pytest.mark.parametrize("cau, suong", [
    ("Đã tạo bản nháp, chị bấm Duyệt.", True),                                   # bịa: lượt này không có nháp
    ("Tôi sẽ ghi lại và lập hóa đơn ngay.", True),                               # hứa suông
    ("Anh bấm Duyệt chỉ số ở Chờ duyệt trước để em lập hóa đơn nhé.", False),     # đúng: chờ chủ trọ duyệt
    ("Anh gửi giúp em số nước kỳ này để em lập hóa đơn.", False),                # đúng: xin số
    ("Phòng 2 chưa có chỉ số điện kỳ này.", False),
])
def test_noi_suong(cau, suong):
    from app.agent import _noi_suong

    assert _noi_suong(cau) is suong


def test_nhac_duyet_truoc_khi_lap_hoa_don_khong_bi_chan(ctx):
    """Lỗi thật benchmark 30/11 (vòng 5): câu đúng 'duyệt trước để em lập hóa đơn' bị ép gọi tool rồi bị thay."""
    from tests.fakes import tra_loi

    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    cau = "Chỉ số điện và nước phòng 2 đang chờ duyệt, anh bấm Duyệt ở Chờ duyệt trước để em lập hóa đơn nhé."
    bedrock.them(tra_loi(cau))
    _, r = call(app, "POST", "/api/chat", {"text": "xin hóa đơn thanh toán phòng 2"}, tok)
    assert r["tra_loi"] == cau and len(bedrock.calls) == 1


# ---------- mã VietQR do code tạo, không để mô hình tự chế link ngân hàng ----------

def test_bo_link_ngan_hang_mo_hinh_tu_che():
    from app import config
    from app.agent import bo_link_la

    goc = config.PUBLIC_WEB_URL
    t = bo_link_la(f"Chuyển khoản tại [đây](https://pay.tpbank.com/redirect?amount=1&content=P1) hoặc "
                   f"https://pay.tpbank.com/x?a=1 . Link hóa đơn: {goc}/hoa-don?t=abc", co_qr=True)
    assert "tpbank" not in t and "Chuyển khoản tại đây" in t and "(xem mã QR bên dưới)" in t
    assert f"{goc}/hoa-don?t=abc" in t


def test_link_la_khong_co_qr_thi_bo_han():
    """Lỗi thật 01/12: 'Vui lòng thanh toán theo link này: <(xem mã QR bên dưới)>' mà lượt đó không có QR."""
    from app.agent import bo_link_la

    t = bo_link_la("Chào bạn, bạn còn nợ 3.980.000đ. Vui lòng thanh toán theo link này: <https://abc.xyz/pay?x=1>")
    assert "http" not in t and "<" not in t and "QR" not in t and "link này:" not in t


def test_bao_tien_no_doi_giua_cac_luot(ctx):
    """Lỗi thật 01/12: cùng cuộc trò chuyện, P2 đã trả mà mô hình vẫn chép 'P2 còn nợ' từ lượt trước."""
    from tests.fakes import tra_loi

    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(tra_loi("Phòng 2 còn nợ 2.873.000đ."), tra_loi("Không còn ai nợ."), tra_loi("ok"))
    _, a = call(app, "POST", "/api/chat", {"text": "còn ai nợ ko"}, tok)
    _, s = call(app, "GET", "/api/state", token=tok)
    hd = next(h for h in s["hoa_don"] if h["phong"] == "P2" and h["tong"] > h["da_thu"])
    call(app, "POST", f"/api/hoa-don/{hd['ma_hd']}/thu", {"so_tien": hd["tong"] - hd["da_thu"]}, tok)  # bấm "đã thu"
    call(app, "POST", "/api/chat", {"text": "còn phòng nào nợ ko", "phien": a["phien"]}, tok)
    gui = bedrock.calls[-1]["messages"][-1]["content"][0]["text"]
    assert "Cập nhật từ lượt trước" in gui and f"P2 {K.ten_ky(hd['ky'])} ĐÃ THU ĐỦ (trước còn" in gui
    call(app, "POST", "/api/chat", {"text": "ok", "phien": a["phien"]}, tok)  # không đổi gì → không báo lại
    assert "Cập nhật từ lượt trước" not in bedrock.calls[-1]["messages"][-1]["content"][0]["text"]


def test_xem_hoa_don_tra_ma_de_hien_qr_va_luu_lich_su(ctx):
    from tests.fakes import goi_tool, tra_loi

    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(goi_tool("xem_hoa_don", {"phong": "P5"}),
                 tra_loi("Mã QR của P5 ở bên dưới: https://pay.tpbank.com/redirect?amount=500000"))
    _, r = call(app, "POST", "/api/chat", {"text": "cho tôi mã QR phòng 5"}, tok)
    _, s = call(app, "GET", "/api/state", token=tok)
    ma = next(h["ma_hd"] for h in s["hoa_don"] if h["phong"] == "P5" and h["tong"] > h["da_thu"])
    assert r["qr"] == [ma] and "tpbank" not in r["tra_loi"]
    _, p = call(app, "GET", f"/api/phien/{r['phien']}", token=tok)
    assert p["tin"][-1]["qr"] == [ma]  # mở lại cuộc trò chuyện vẫn thấy QR


def test_duyet_lap_hoa_don_tra_ve_cac_hoa_don_vua_lap(svc):
    svc.duyet_nhap("ct1", svc.de_xuat_chi_so("ct1", "P2", "dien", _moc(svc, "P2") + 80)["id"])
    kq = svc.duyet_nhap("ct1", svc.de_xuat_lap_hoa_don("ct1", phongs=["P2"])["id"])
    assert kq["hoa_don"] == [svc.hoa_don("ct1", svc.ky_hien_tai(), "P2")["ma_hd"]]


# ---------- lỗi thật trên web 30/11: phí xe máy cũ tính theo phòng; số dự kiến bị nói thành hóa đơn ----------

def _phi_xe_theo_phong(svc):
    svc.duyet_nhap("ct1", svc.de_xuat_sua_bang_gia("ct1", {"bo_phi": ["Gửi xe"], "phi": [
        {"ten": "Tiền xe máy", "so_tien": 100_000, "don_vi": "phòng"}]})["id"])


def test_khai_so_xe_khi_phi_dang_tinh_theo_phong_thi_huong_dan_doi(svc):
    _phi_xe_theo_phong(svc)
    with pytest.raises(LoiNghiepVu, match="hiện tính mỗi phòng.*sua_bang_gia"):
        svc.de_xuat_cap_nhat_phong("ct1", "P1", {"so_luong_phi": [{"ten": "xe máy", "so_luong": 2}]})


def test_doi_sang_theo_so_xe_va_khai_so_xe_cung_luot(svc):
    """Bảng giá đổi trong bản nháp chưa duyệt → vẫn khai được số xe; duyệt theo thứ tự → hóa đơn đúng."""
    _phi_xe_theo_phong(svc)
    bg = svc.de_xuat_sua_bang_gia("ct1", {"phi": [{"ten": "xe máy", "so_tien": 100_000, "don_vi": "xe"}]})
    assert "Tiền xe máy 100.000đ/xe" in bg["mo_ta"]  # giữ tên cũ, đổi cách tính
    sl = svc.de_xuat_cap_nhat_phong("ct1", "P1", {"so_luong_phi": [{"ten": "xe máy", "so_luong": 2}]})
    svc.duyet_nhap("ct1", bg["id"])
    svc.duyet_nhap("ct1", sl["id"])
    hd = _chot_va_lap(svc, "P1")
    assert any(x["mo_ta"] == "Tiền xe máy (2 xe)" and x["thanh_tien"] == 200_000 for x in hd["dong"])


def test_so_du_kien_khong_bi_coi_la_hoa_don(svc):
    from app import ngu_canh

    svc.duyet_nhap("ct1", svc.de_xuat_chi_so("ct1", "P1", "dien", _moc(svc, "P1") + 98)["id"])
    assert "P1: " in ngu_canh.anh_chup(svc, "ct1") and "CHƯA LẬP hóa đơn kỳ này (chỉ là số DỰ KIẾN" in ngu_canh.anh_chup(svc, "ct1")


def test_xem_hoa_don_ky_nay_chua_lap_noi_ro(ctx):
    from tests.fakes import goi_tool, tra_loi

    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    _, s = call(app, "GET", "/api/state", token=tok)
    call(app, "POST", "/api/chi-so", {"phong": "P1", "loai": "dien", "gia_tri": s["phong"][0]["chi_so_truoc"]["dien"] + 98}, tok)
    bedrock.them(goi_tool("xem_hoa_don", {"phong": "P1"}), tra_loi("ok"))
    _, r = call(app, "POST", "/api/chat", {"text": "chi tiết hóa đơn phòng 1"}, tok)
    kq = bedrock.calls[-1]["messages"][-1]["content"][0]["toolResult"]["content"][0]["json"]
    assert "CHƯA LẬP" in (kq.get("loi") or kq.get("luu_y")) and "lap_hoa_don" in (kq.get("loi") or kq.get("luu_y"))
    assert r["qr"] == [] or kq.get("luu_y")  # chưa lập thì không có QR của kỳ này


def test_them_xe_dap_khong_ghi_de_xe_may(svc):
    svc.duyet_nhap("ct1", svc.de_xuat_sua_bang_gia("ct1", {"bo_phi": ["Gửi xe"], "phi": [
        {"ten": "Gửi xe máy", "so_tien": 100_000, "don_vi": "chiếc"}]})["id"])
    d = svc.de_xuat_sua_bang_gia("ct1", {"phi": [{"ten": "xe đạp", "so_tien": 50_000, "don_vi": "chiếc"}]})
    assert "thêm phí xe đạp" in d["mo_ta"]
    svc.duyet_nhap("ct1", d["id"])
    ten = [f["ten"] for f in svc.profile("ct1")["bang_gia"]["phi_co_dinh"]]
    assert "Gửi xe máy" in ten and "xe đạp" in ten
    with pytest.raises(LoiNghiepVu, match="khớp nhiều"):
        svc.de_xuat_sua_bang_gia("ct1", {"bo_phi": ["xe"]})


# ---------- benchmark Bedrock thật 30/11 (vòng 7) ----------

def test_chu_tro_noi_ro_don_vi_dem_thi_code_tu_doi_phi_va_khai_so(ctx):
    """'tiền xe máy là 100k 1 xe, phòng 1 có 2 xe' → mô hình chỉ gọi cap_nhat_phong; code tự thêm nháp đổi bảng giá."""
    from tests.fakes import goi_tool, tra_loi

    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    ct = _ct(tok)
    app.svc.duyet_nhap(ct, app.svc.de_xuat_sua_bang_gia(ct, {"bo_phi": ["Gửi xe"], "phi": [
        {"ten": "Tiền xe máy", "so_tien": 100_000, "don_vi": "phòng"}]})["id"])
    bedrock.them(goi_tool("cap_nhat_phong", {"phong": "P1", "so_luong_phi": [{"ten": "xe máy", "so_luong": 2}]}),
                 tra_loi("Đã tạo 2 bản nháp, anh duyệt bảng giá trước rồi duyệt số xe."))
    _, r = call(app, "POST", "/api/chat", {"text": "tiền xe máy là 100k 1 xe, phòng 1 có 2 xe"}, tok)
    assert [n["loai"] for n in r["ban_nhap"]] == ["bang_gia", "cap_nhat_phong"]
    assert "Tiền xe máy 100.000đ/xe" in r["ban_nhap"][0]["mo_ta"]
    from tests.tro_giup import duyet_het
    duyet_het(app, tok)
    phi = next(f for f in app.svc.profile(ct)["bang_gia"]["phi_co_dinh"] if f["ten"] == "Tiền xe máy")
    assert phi["tinh_theo"] == "so_luong" and app.svc.phong(ct, "P1")["so_luong_phi"]["Tiền xe máy"] == 2


def test_khong_noi_don_vi_dem_thi_khong_tu_doi(ctx):
    from tests.fakes import goi_tool, tra_loi

    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    ct = _ct(tok)
    app.svc.duyet_nhap(ct, app.svc.de_xuat_sua_bang_gia(ct, {"bo_phi": ["Gửi xe"], "phi": [
        {"ten": "Tiền xe máy", "so_tien": 100_000, "don_vi": "phòng"}]})["id"])
    bedrock.them(goi_tool("cap_nhat_phong", {"phong": "P1", "so_luong_phi": [{"ten": "xe máy", "so_luong": 2}]}), tra_loi("ok"))
    _, r = call(app, "POST", "/api/chat", {"text": "phòng 1 có 2 xe máy"}, tok)
    assert r["ban_nhap"] == []  # không đủ căn cứ để đổi cách tính → để mô hình hỏi lại


@pytest.mark.parametrize("cau, dv", [
    ("tiền xe máy là 100k 1 xe", "xe"), ("xe máy 100k mỗi chiếc", "chiếc"), ("xe máy 100k/chiếc", "chiếc"),
    ("xe máy 100k", None), ("phòng 1 có 2 xe máy", None),
])
def test_don_vi_dem_trong_cau(cau, dv):
    from app.agent import don_vi_dem_trong_cau

    assert don_vi_dem_trong_cau("Tiền xe máy", [cau]) == dv


def test_json_lot_ra_chu_tro_thi_viet_lai(ctx):
    from tests.fakes import tra_loi

    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(tra_loi('Hãy đổi bảng giá:\n```\n[{"ten": "Tiền xe máy", "so_tien": 100000}]\n```'),
                 tra_loi("Anh muốn đổi phí xe máy sang tính theo số xe không ạ?"))
    _, r = call(app, "POST", "/api/chat", {"text": "x"}, tok)
    assert r["tra_loi"] == "Anh muốn đổi phí xe máy sang tính theo số xe không ạ?"


def test_chi_tiet_hoa_don_khong_dua_hoa_don_cu_da_thu_du(ctx):
    from tests.fakes import goi_tool, tra_loi

    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(goi_tool("xem_hoa_don", {"phong": "P1"}), tra_loi("ok"))
    _, r = call(app, "POST", "/api/chat", {"text": "chi tiết hóa đơn phòng 1"}, tok)
    kq = bedrock.calls[-1]["messages"][-1]["content"][0]["toolResult"]["content"][0]["json"]
    assert "CHƯA LẬP" in kq["loi"] and "tong" not in kq and r["qr"] == []


# ---------- dấu vết lượt chat + xóa trò chuyện (để tìm lỗi chỉ xảy ra trên tài khoản thật) ----------

def test_luu_dau_vet_moi_luot(ctx, capsys):
    from tests.fakes import goi_tool, tra_loi

    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(tra_loi("Đã tạo bản nháp, chị bấm Duyệt."), goi_tool("xem_phong", {"phong": "P1"}),
                 tra_loi("Anh muốn thêm thông tin gì cho người ở P1 ạ?"))
    call(app, "POST", "/api/chat", {"text": "THÊM THÔNG TIN NGƯỜI Ở PHÒNG 1"}, tok)
    vet = app.store.get(f"CT#{_ct(tok)}", "DAUVET")
    luot = vet["luot"][-1]
    assert luot["chu_tro"] == "THÊM THÔNG TIN NGƯỜI Ở PHÒNG 1" and "SỔ TRỌ HIỆN TẠI" in vet["system_luot_cuoi"]
    loai = [next(iter(b)) for b in luot["buoc"]]
    assert loai[0] == "gui_ai" and "chan" in loai and "tool" in loai and loai[-1] == "tra_loi_chu_tro"
    import importlib.util, pathlib
    spec = importlib.util.spec_from_file_location("xdv", pathlib.Path("scripts/xem_dau_vet.py"))
    xdv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(xdv)
    xdv.in_luot(luot)  # in được, không lỗi
    out = capsys.readouterr().out
    assert "[CHẶN]" in out and "[tool xem_phong]" in out and "[chủ trọ nhận]" in out


def test_dau_vet_giu_8_luot(ctx):
    from tests.fakes import tra_loi

    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    for i in range(10):
        bedrock.them(tra_loi(f"ok {i}"))
        call(app, "POST", "/api/chat", {"text": f"câu {i}"}, tok)
    luot = app.store.get(f"CT#{_ct(tok)}", "DAUVET")["luot"]
    assert len(luot) == 8 and luot[-1]["chu_tro"] == "câu 9"


def test_phien_tro_chuyen_rieng_biet(ctx):
    """Mỗi cuộc trò chuyện là một phiên: AI chỉ thấy lịch sử của phiên đang mở; xóa phiên không đụng dữ liệu nhà trọ."""
    from tests.fakes import tra_loi

    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(tra_loi("Chỉ số điện của P1 chưa có."), tra_loi("ok"), tra_loi("Anh muốn thêm tên hay số người ạ?"))
    _, a = call(app, "POST", "/api/chat", {"text": "THÊM THÔNG TIN NGƯỜI Ở PHÒNG 1"}, tok)
    _, a2 = call(app, "POST", "/api/chat", {"text": "tiếp", "phien": a["phien"]}, tok)
    assert a2["phien"] == a["phien"] and len(bedrock.calls[-1]["messages"]) == 3  # cùng phiên: thấy lượt trước
    _, b = call(app, "POST", "/api/chat", {"text": "thêm thông tin người ở phòng 1"}, tok)  # cuộc trò chuyện mới
    assert b["phien"] != a["phien"] and len(bedrock.calls[-1]["messages"]) == 1  # phiên mới: không mang câu sai cũ
    _, ds = call(app, "GET", "/api/phien", token=tok)
    assert [p["id"] for p in ds["phien"]] == [b["phien"], a["phien"]]  # mới nhất trước
    assert ds["phien"][1]["tieu_de"] == "Thêm thông tin người ở phòng 1" and ds["phien"][1]["so_tin"] == 4
    st, _ = call(app, "POST", f"/api/phien/{a['phien']}/xoa", {}, tok)
    _, ds = call(app, "GET", "/api/phien", token=tok)
    _, s = call(app, "GET", "/api/state", token=tok)
    assert st == 200 and [p["id"] for p in ds["phien"]] == [b["phien"]] and s["phong"]
    st, _ = call(app, "GET", f"/api/phien/{a['phien']}", token=tok)
    assert st == 404


def test_phien_khac_nha_tro_khong_doc_duoc(ctx):
    from tests.fakes import tra_loi

    app, bedrock = ctx
    tok1, tok2 = tai_khoan_thu(app), tai_khoan_thu(app)
    bedrock.them(tra_loi("ok"), tra_loi("ok"))
    _, a = call(app, "POST", "/api/chat", {"text": "bí mật"}, tok1)
    st, _ = call(app, "GET", f"/api/phien/{a['phien']}", token=tok2)
    assert st == 404
    _, b = call(app, "POST", "/api/chat", {"text": "x", "phien": a["phien"]}, tok2)  # mã phiên nhà trọ khác → phiên mới
    assert b["phien"] != a["phien"] and len(bedrock.calls[-1]["messages"]) == 1


def test_chuyen_lich_su_chat_cu_thanh_phien(ctx):
    app, _ = ctx
    tok = tai_khoan_thu(app)
    app.store.put(f"CT#{_ct(tok)}", "CHAT", {"tin": [{"role": "user", "text": "cũ"}, {"role": "assistant", "text": "ok"}]})
    _, ds = call(app, "GET", "/api/phien", token=tok)
    assert ds["phien"][0]["tieu_de"] == "Trò chuyện trước đây" and ds["phien"][0]["so_tin"] == 2
    assert app.store.get(f"CT#{_ct(tok)}", "CHAT") is None



# ---------- kỳ ĐANG THU: cuối tháng 11 / đầu tháng 12 đều là thu tiền tháng 11 ----------

@pytest.mark.parametrize("ngay, ky", [
    ("2026-11-30", "2026-11"), ("2026-12-01", "2026-11"), ("2026-12-05", "2026-11"), ("2026-12-15", "2026-11"),
    ("2026-12-16", "2026-12"), ("2026-11-20", "2026-11"), ("2027-01-03", "2026-12"), ("2026-01-10", "2025-12"),
])
def test_ky_thu_theo_ngay(ngay, ky):
    from datetime import datetime

    assert K.ky_thu(datetime.fromisoformat(ngay + "T09:00:00+07:00")) == ky


def _svc_ngay(ngay: str) -> Service:
    from datetime import datetime

    s = Service(MemoryStore(), now=lambda: datetime.fromisoformat(ngay + "T09:00:00+07:00"))
    dung_kich_ban(s, "ct1", "co_du_lieu")
    return s


def test_dau_thang_12_chot_so_vao_ky_thang_11():
    """Lỗi thật 01/12: chốt số / lập hóa đơn hôm 01/12 bị tính là tháng 12 → hóa đơn sai tháng, mất mốc tháng 11."""
    s = _svc_ngay("2026-12-01")
    d = s.de_xuat_chi_so("ct1", "P2", "dien", s.moc_truoc("ct1", "2026-11", "P2", "dien") + 80)
    assert d["payload"]["ky"] == "2026-11" and "tháng 11/2026" in d["mo_ta"]
    s.duyet_nhap("ct1", d["id"])
    lap = s.de_xuat_lap_hoa_don("ct1", phongs=["P2"])
    assert lap["payload"]["ky"] == "2026-11" and "tháng 11/2026" in lap["mo_ta"]


def test_dau_thang_van_ghi_duoc_cho_thang_lich_nhung_khong_qua():
    s = _svc_ngay("2026-12-02")
    assert s.de_xuat_dieu_chinh("ct1", "P2", "x", 10_000, ky="2026-12")["payload"]["ky"] == "2026-12"
    with pytest.raises(LoiNghiepVu, match="chưa tới"):
        s.de_xuat_dieu_chinh("ct1", "P2", "x", 10_000, ky="2027-01")


def test_prompt_noi_ro_ky_dang_thu():
    from app.agent import _system

    sp = _system(_svc_ngay("2026-12-01"), "ct1")
    assert "Hôm nay: 01/12/2026. KỲ ĐANG THU: tháng 11/2026 (2026-11)" in sp
    assert '"tháng trước" = tháng 10/2026' in " ".join(sp.split())
    assert '"tháng 12" → 2026-12' in sp


# ---------- xóa thông tin người thuê: trả phòng, xóa SĐT / giá riêng ----------

def test_tra_phong_xoa_thong_tin(svc):
    """01/12: còn nợ thì không cho trả phòng (xem tests/test_tra_phong_hoa_don.py); P2 trả đủ rồi mới trả phòng."""
    with pytest.raises(LoiNghiepVu, match="còn nợ"):
        svc.de_xuat_cap_nhat_phong("ct1", "P2", {"tra_phong": True})
    for h in svc.hoa_dons("ct1"):
        if h["phong"] == "P2" and h["tong"] > h["da_thu"]:
            svc.ghi_thu("ct1", h["ma_hd"], h["tong"] - h["da_thu"])
    d = svc.de_xuat_cap_nhat_phong("ct1", "P2", {"tra_phong": True})
    assert "trả phòng" in d["mo_ta"]
    assert svc.phong("ct1", "P2")["ten_nguoi_thue"]  # chưa duyệt thì chưa xóa
    svc.duyet_nhap("ct1", d["id"])
    r = svc.phong("ct1", "P2")
    assert (r["ten_nguoi_thue"], r["sdt"], r["so_nguoi"], r["so_luong_phi"]) == (None, None, 1, {})
    assert r["chi_so_dau"]["dien"] is not None  # chỉ số giữ nguyên
    assert [h for h in svc.hoa_dons("ct1") if h["phong"] == "P2"] == []
    with pytest.raises(LoiNghiepVu, match="đang trống"):
        svc.de_xuat_cap_nhat_phong("ct1", "P2", {"tra_phong": True})


def test_doi_nguoi_thue_trong_mot_ban_nhap(svc):
    d = svc.de_xuat_cap_nhat_phong("ct1", "P1", {"tra_phong": True, "ten_nguoi_thue": "Mai", "so_nguoi": 1})
    svc.duyet_nhap("ct1", d["id"])
    r = svc.phong("ct1", "P1")
    assert (r["ten_nguoi_thue"], r["sdt"], r["so_nguoi"]) == ("Mai", None, 1)


def test_xoa_rieng_sdt_va_gia_rieng(svc):
    svc.duyet_nhap("ct1", svc.de_xuat_cap_nhat_phong("ct1", "P3", {"xoa": ["sdt", "gia_phong"]})["id"])
    r = svc.phong("ct1", "P3")
    assert r["sdt"] is None and r["gia_phong"] is None and r["ten_nguoi_thue"]
    with pytest.raises(LoiNghiepVu, match="Không xóa được"):
        svc.de_xuat_cap_nhat_phong("ct1", "P3", {"xoa": ["ten_nguoi_thue"]})


def test_nut_tra_phong_khong_qua_ai(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    st, r = call(app, "POST", "/api/phong/P2/tra-phong", {}, tok)  # P2 còn nợ → chặn
    assert st == 400 and "còn nợ" in r["loi"]
    st, r = call(app, "POST", "/api/phong/P3/tra-phong", {}, tok)  # P3 đã trả đủ → trả phòng, xóa hóa đơn
    _, s = call(app, "GET", "/api/state", token=tok)
    assert st == 200 and bedrock.calls == []
    assert s["phong"][2]["ten_nguoi_thue"] is None and s["ban_nhap"] == []
    assert [h for h in s["hoa_don"] if h["phong"] == "P3"] == []

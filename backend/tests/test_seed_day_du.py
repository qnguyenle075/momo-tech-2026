"""Kịch bản `day_du` cho tài khoản thử: đủ dữ liệu để thử mọi chức năng, làm mới được."""

from app import phien
from app.seed import tao_tai_khoan_thu
from app.service import Service
from app.store import MemoryStore


def test_day_du_co_du_moi_thu_va_lam_moi_duoc():
    svc = Service(MemoryStore())
    r = tao_tai_khoan_thu(svc, "giamkhao1", "day_du")
    ct, ky = r["ct"], svc.ky_hien_tai()
    assert r["mat_khau"] and svc.profile(ct)["thu_nghiem"] and svc.profile(ct)["chu_tro"]["ho_ten"]
    phong = {p["ma"]: p for p in svc.phongs(ct)}
    assert len(phong) == 8 and phong["P8"]["ten_nguoi_thue"] is None  # P8 đã trả phòng
    # chỉ số kỳ trước của P2/P3/P4 khớp ảnh đồng hồ mẫu; kỳ này chưa chốt (để thử gửi ảnh)
    for ma, so in (("P2", 12180), ("P3", 11630), ("P4", 10020)):
        from app import ky as K
        assert svc.s.get(f"CT#{ct}", f"CHISO#{K.ky_truoc(ky)}#{ma}#dien")["gia_tri"] == so
        assert svc.s.get(f"CT#{ct}", f"CHISO#{ky}#{ma}#dien") is None
    no = {(x["phong"], x["ky"]) for x in svc.cong_no(ct)["chi_tiet"]}
    from app import ky as K
    assert no == {("P2", K.ky_truoc(ky)), ("P5", K.ky_truoc(ky)), ("P4", ky), ("P6", ky)}  # P4: hóa đơn riêng
    so_thu = svc.so_thu(ct)
    assert len({x["luc"][:7] for x in so_thu}) >= 4 and {x["nguon"] for x in so_thu} >= {"tien_mat", "bien_lai", "tro_ly"}
    assert "P8" in {x["phong"] for x in so_thu}  # trả phòng xóa hóa đơn nhưng sổ thu còn
    assert len(svc.hop_dongs(ct)) == 3 and len(svc.nhaps(ct)) == 2
    assert len(phien.danh_sach(svc.s, ct)) == 2
    # làm mới: dữ liệu như cũ, không nhân đôi
    r2 = tao_tai_khoan_thu(svc, "giamkhao1", "day_du")
    assert r2["lam_moi"] and r2["ct"] == ct and len(svc.hop_dongs(ct)) == 3 and len(svc.so_thu(ct)) == len(so_thu)


def test_hoi_thoai_mau_khong_co_cau_da_ghi_ma_khong_qua_ban_nhap():
    # Lỗi tìm thấy khi kiểm thử 02/12: hội thoại mẫu có câu "em đã ghi phòng 1 đã thu đủ" mà không có bản nháp / Duyệt,
    # trái nguyên tắc "AI chỉ soạn nháp" ngay trên tài khoản giám khảo
    svc = Service(MemoryStore())
    ct = tao_tai_khoan_thu(svc, "giamkhao1", "day_du")["ct"]
    da_kiem = False
    for p in phien.danh_sach(svc.s, ct):
        tin = phien.doc(svc.s, ct, p["id"])["tin"]
        for truoc, t in zip(tin, tin[1:]):
            if t["role"] == "assistant" and "trả đủ" in truoc["text"]:
                assert [n["loai"] for n in t.get("nhap") or []] == ["thu_tien"], t
                da_kiem = True
    assert da_kiem  # có đúng đoạn chat ghi thu trong hội thoại mẫu

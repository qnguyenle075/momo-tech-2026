"""
Tài khoản thử nghiệm do đội tạo (script `scripts/tai_khoan_thu.py`), toàn bộ là dữ liệu giả.
- Mỗi kịch bản trong `KICH_BAN` điền dữ liệu ban đầu cho một nhà trọ:
  `trong` (nhà trọ trống) và `co_du_lieu` (6 phòng, 2 kỳ trước đã có chỉ số và hóa đơn,
  P2 còn nợ, P5 trả thiếu; kỳ hiện tại CHƯA có chỉ số) và `day_du` (8 phòng, 4 kỳ, đủ mọi chức năng: xem `_day_du`).
- `tao_tai_khoan_thu`: tạo tài khoản mới, hoặc xóa sạch dữ liệu rồi điền lại (giữ `ct` và mật khẩu).
- Profile có cờ `thu_nghiem`: chỉ cờ này mới bật nút giả lập tiền về.
- `tao_giao_dich_gia_lap`: dựng giao dịch "tiền về" giả cho nút giả lập (thay cho webhook SePay).
"""

from __future__ import annotations

import secrets
import uuid
from typing import Callable

from . import ky as K
from .ngan_hang import bo_dau
from .service import LoiNghiepVu, Service, chuan_hoa_ma_phong

NGUOI_THUE = [  # tên và SĐT giả
    ("Nguyễn Văn An", "0900000001", 2),
    ("Trần Thị Bình", "0900000002", 1),
    ("Lê Hoàng Cường", "0900000003", 3),
    ("Phạm Minh Duy", "0900000004", 2),
    ("Võ Thị Em", "0900000005", 1),
    ("Đặng Quốc Phong", "0900000006", 2),
]
# Chỉnh để KHỚP ảnh đồng hồ mẫu (web/public/mau): kỳ trước của P2/P3/P4 = 12180/11630/10020,
# nên ảnh mẫu 12268/11718/10111 cho mức dùng hợp lý (+88/+88/+91 số).
DIEN_DAU = [1200, 12062, 11318, 9841, 640, 1980]
SO_XE = [2, 0, 1, 2, 1, 1]  # phí gửi xe theo số chiếc; P2 không có xe (giữ số nợ mẫu 2.873.000đ)
DIEN_DUNG = [[95, 102], [60, 58], [150, 162], [88, 91], [45, 47], [120, 118]]  # 2 kỳ trước

BANG_GIA = {
    "gia_phong": 2_500_000,
    "don_gia_dien": 3_500,
    "cach_tinh_nuoc": "theo_nguoi",
    "don_gia_nuoc": 100_000,
    "phi_co_dinh": [
        {"ten": "Wifi", "so_tien": 50_000, "theo_nguoi": False},
        {"ten": "Rác", "so_tien": 20_000, "theo_nguoi": True},
        {"ten": "Gửi xe", "so_tien": 100_000, "tinh_theo": "so_luong", "don_vi": "chiếc"},
    ],
    "lam_tron_boi_so": 1000,
    "kieu_lam_tron": "gan_nhat",
}


NGAN_HANG_GIA = {"bin": "970422", "ten_ngan_hang": "MB Bank", "so_tk": "0000000000", "ten_tk": "NHA TRO THU NGHIEM"}


def _profile(svc: Service, ct: str, kich_ban: str, ten: str, bang_gia: dict | None) -> None:
    # Không ghi ACCT#: tài khoản giả không được nhận webhook SePay.
    svc.luu_profile(ct, {"ct": ct, "ten": ten, "thu_nghiem": True, "kich_ban": kich_ban,
                         "ngan_hang": dict(NGAN_HANG_GIA), "bang_gia": bang_gia})


def _trong(svc: Service, ct: str) -> None:
    _profile(svc, ct, "trong", "Nhà trọ thử nghiệm", None)


def _co_du_lieu(svc: Service, ct: str) -> None:
    _profile(svc, ct, "co_du_lieu", "Nhà trọ Hoa Mai (thử nghiệm)", dict(BANG_GIA))
    k_nay = svc.ky_hien_tai()
    k1 = K.ky_truoc(k_nay)
    k2 = K.ky_truoc(k1)
    for i, ((ten, sdt, n), dau) in enumerate(zip(NGUOI_THUE, DIEN_DAU), start=1):
        svc.luu_phong(ct, {"ma": f"P{i}", "so_nguoi": n, "ten_nguoi_thue": ten, "sdt": sdt,
                           "gia_phong": 2_800_000 if i == 3 else None, "chi_so_dau": {"dien": dau, "nuoc": 0},
                           "so_luong_phi": {"Gửi xe": SO_XE[i - 1]}})
        so = dau
        for ky, dung in zip((k2, k1), DIEN_DUNG[i - 1]):
            so += dung
            svc.s.put(f"CT#{ct}", f"CHISO#{ky}#P{i}#dien", {"ky": ky, "ma": f"P{i}", "loai": "dien", "gia_tri": so})
    svc._xoa_cache(ct)  # ghi thẳng CHISO# (không qua bản nháp) → bỏ cache chỉ số nếu đang trong phiên

    for ky in (k2, k1):
        for r in svc.phongs(ct):
            svc._luu_hoa_don(ct, ky, r["ma"])

    # Thu tiền: kỳ k2 thu đủ; kỳ k1: P2 chưa trả, P5 trả thiếu 500k, còn lại đủ.
    for ky in (k2, k1):
        for hd in svc.hoa_dons(ct, ky):
            if ky == k1 and hd["phong"] == "P2":
                continue
            so_tien = hd["tong"] - (500_000 if ky == k1 and hd["phong"] == "P5" else 0)
            svc.xu_ly_giao_dich(ct, {
                "id": f"mau-{uuid.uuid4().hex[:10]}", "nguon": "mau", "ngan_hang": "MB Bank",
                "so_tk": "0000000000", "thoi_gian": f"{ky}-05 09:00:00", "so_tien": so_tien,
                "noi_dung": f"{hd['ma_hd']} {hd['ten_nguoi_thue']} chuyen tien phong", "ma_tham_chieu": None,
            })


# Báo tiến độ khi dựng kịch bản dài (script CloudShell gán = print; DynamoDB mất vài chục giây, không in gì thì như bị treo)
bao_tien_do: Callable[[str], None] = lambda _s: None


def _day_du(svc: Service, ct: str) -> None:
    with svc.phien():  # bộ nhớ đệm chỉ số trong lúc dựng: bớt nhiều lần đọc DynamoDB
        _day_du_dung(svc, ct)


def _day_du_dung(svc: Service, ct: str) -> None:
    """Nhà trọ "đang chạy thật" để thử MỌI chức năng (toàn bộ dữ liệu giả):
    - 8 phòng: P1–P7 có người; P8 trống (người cũ đã trả phòng, còn trong sổ thu) để thử thêm người mới + hợp đồng.
    - 4 kỳ trước có chỉ số, hóa đơn, đã thu (tiền mặt, biên lai, qua trợ lý), ngày nhận rải theo từng tháng → Sổ thu có
      biểu đồ. Kỳ trước: P2 chưa trả, P5 trả thiếu; P3 có khoản trừ sửa vòi nước.
    - Kỳ này: P1, P6, P7 đã chốt số; P1, P6 đã lập hóa đơn (P1 đã thu tiền mặt), P7 chưa lập; P4 có hóa đơn riêng.
      P2/P3/P4 chưa chốt số: kỳ trước khớp ảnh đồng hồ mẫu (12180/11630/10020) để thử gửi ảnh.
    - Hợp đồng đã duyệt cho P1, P3, P6; thông tin chủ trọ có sẵn. 2 bản nháp chờ duyệt kèm một cuộc trò chuyện mẫu."""
    from datetime import datetime

    from . import phien

    _profile(svc, ct, "day_du", "Nhà trọ Hoa Mai (thử nghiệm)", dict(BANG_GIA))
    svc.cai_chu_tro(ct, {"ho_ten": "Nguyễn Văn Hòa", "ngay_sinh": "15/03/1975", "cccd": "079000000001",
                         "ngay_cap": "10/05/2021", "noi_cap": "Cục Cảnh sát QLHC về TTXH",
                         "dia_chi": "12 Đường Số 3, Phường 7, Quận 3, TP. Hồ Chí Minh", "sdt": "0900000099",
                         "dia_chi_nha_tro": "45 Hẻm 12, Đường Số 8, Phường Linh Trung, TP. Thủ Đức"})
    gio_that = svc.now
    tz = gio_that().tzinfo
    k_nay = svc.ky_hien_tai()
    ky_cu = [k_nay]
    for _ in range(4):
        ky_cu.insert(0, K.ky_truoc(ky_cu[0]))
    k4, k3, k2, k1 = ky_cu[:4]

    nguoi = NGUOI_THUE + [("Hoàng Thị Giang", "0900000007", 1), ("Bùi Văn Hùng", "0900000008", 2)]
    so_xe = SO_XE + [1, 2]
    # Điện dùng mỗi kỳ (k4, k3, k2, k1); kỳ cuối của P2/P3/P4 giữ đúng như kịch bản co_du_lieu (khớp ảnh mẫu)
    dung = [[92, 98, 95, 102], [55, 61, 60, 58], [140, 155, 150, 162], [80, 85, 88, 91],
            [42, 50, 45, 47], [110, 125, 120, 118], [65, 70, 72, 68], [90, 96, 101, 0]]
    cuoi_k1 = {2: 12180, 3: 11630, 4: 10020}
    for i, ((ten, sdt, n), xe) in enumerate(zip(nguoi, so_xe), start=1):
        dau = cuoi_k1[i] - sum(dung[i - 1]) if i in cuoi_k1 else [1012, 0, 0, 0, 450, 1730, 3300, 5120][i - 1]
        svc.luu_phong(ct, {"ma": f"P{i}", "so_nguoi": n, "ten_nguoi_thue": ten, "sdt": sdt,
                           "gia_phong": 2_800_000 if i == 3 else None, "chi_so_dau": {"dien": dau, "nuoc": 0},
                           "so_luong_phi": {"Gửi xe": xe}})
        so = dau
        for ky, d in zip((k4, k3, k2, k1), dung[i - 1]):
            if i == 8 and ky == k1:
                break  # P8 dọn đi trước kỳ k1
            so += d
            svc.s.put(f"CT#{ct}", f"CHISO#{ky}#P{i}#dien", {"ky": ky, "ma": f"P{i}", "loai": "dien", "gia_tri": so})
    svc._xoa_cache(ct)

    def thu(ky: str, phong: str, bot: int | None, nguon: str, ngay: int, gio: int) -> None:
        """Ghi thu (đủ, hoặc bớt `bot` đồng) với đồng hồ lùi về ngày nhận thật (đầu tháng sau kỳ) để sổ thu có ngày đúng."""
        nam, thang = map(int, K.ky_sau(ky).split("-"))
        svc.now = lambda: datetime(nam, thang, ngay, gio, 15, tzinfo=tz)
        try:
            hd = svc.hoa_don(ct, ky, phong)
            svc.ghi_thu(ct, hd["ma_hd"], hd["tong"] + (bot or 0), nguon=nguon)
        finally:
            svc.now = gio_that

    bao_tien_do("Đã tạo 8 phòng và chỉ số 4 kỳ trước. Đang lập hóa đơn và ghi thu 3 kỳ đầu...")
    nguon_phong = {1: "bien_lai", 2: "tien_mat", 3: "bien_lai", 4: "tro_ly", 5: "tien_mat", 6: "bien_lai",
                   7: "tien_mat", 8: "tro_ly"}
    # 3 kỳ đầu: cả 8 phòng, thu đủ
    for j, ky in enumerate((k4, k3, k2)):
        for i in range(1, 9):
            svc._luu_hoa_don(ct, ky, f"P{i}")
            thu(ky, f"P{i}", None, nguon_phong[i], 2 + (i + j) % 7, 8 + i)
    bao_tien_do("Đang làm kỳ trước (P2 chưa trả, P5 trả thiếu)...")
    # P8 trả phòng (đã trả đủ): xóa người thuê và hóa đơn, giữ chỉ số; sổ thu vẫn còn các khoản của P8
    svc.duyet_nhap(ct, svc.de_xuat_cap_nhat_phong(ct, "P8", {"tra_phong": True})["id"])
    # Kỳ trước: P3 trừ 200k sửa vòi; P2 chưa trả; P5 trả thiếu
    svc.duyet_nhap(ct, svc.de_xuat_dieu_chinh(ct, "P3", "Trừ tiền sửa vòi nước (chủ trọ chịu)", -200_000, ky=k1)["id"])
    for i in range(1, 8):
        svc._luu_hoa_don(ct, k1, f"P{i}")
        if i == 2:
            continue
        thu(k1, f"P{i}", -500_000 if i == 5 else None, nguon_phong[i], 3 + i % 5, 9 + i)

    bao_tien_do("Đang làm kỳ này, hợp đồng, bản nháp và cuộc trò chuyện mẫu...")
    # Kỳ này: P1, P6, P7 đã chốt số
    for i in (1, 6, 7):
        so = svc.s.get(f"CT#{ct}", f"CHISO#{k1}#P{i}#dien")["gia_tri"] + {1: 98, 6: 121, 7: 66}[i]
        svc.s.put(f"CT#{ct}", f"CHISO#{k_nay}#P{i}#dien", {"ky": k_nay, "ma": f"P{i}", "loai": "dien", "gia_tri": so})
    svc._xoa_cache(ct)
    # Cuộc trò chuyện 1: lập hóa đơn P1, P6 (đã duyệt, có thẻ QR); P1 trả đủ, trợ lý ghi thu qua bản nháp đã duyệt
    nhap_hd = svc.de_xuat_lap_hoa_don(ct, None, ["P1", "P6"])
    kq = svc.duyet_nhap(ct, nhap_hd["id"])
    nhap_thu = svc.de_xuat_thu_tien(ct, "P1")  # qua bản nháp như trợ lý thật, không ghi thẳng
    svc.duyet_nhap(ct, nhap_thu["id"])
    luc = svc.now().isoformat()
    p1 = phien.moi("Lập hóa đơn phòng 1 và phòng 6", luc)
    p1["tin"] = [
        {"role": "user", "text": "lập hóa đơn phòng 1 và phòng 6"},
        {"role": "assistant", "text": f"Em đã soạn bản nháp: {nhap_hd['mo_ta']}. Anh/chị kiểm tra rồi bấm Duyệt nhé.",
         "nhap": [{"id": nhap_hd["id"], "mo_ta": nhap_hd["mo_ta"], "loai": "lap_hoa_don"}],
         "qr": kq.get("hoa_don") or []},
        {"role": "user", "text": "phòng 1 đã trả đủ rồi"},  # không ghi "tiền mặt": sổ thu ghi là "Trợ lý ghi thu"
        {"role": "assistant", "text": f"Em đã soạn bản nháp: {nhap_thu['mo_ta']}. Anh/chị bấm Duyệt nhé.",
         "nhap": [{"id": nhap_thu["id"], "mo_ta": nhap_thu["mo_ta"], "loai": "thu_tien"}]},
    ]
    phien.luu(svc.s, ct, p1)
    # Hóa đơn riêng P4
    svc.duyet_nhap(ct, svc.de_xuat_hoa_don_rieng(ct, "P4", "Sửa khóa cửa", 150_000)["id"])
    # Hợp đồng đã duyệt cho P1, P3, P6 (bắt đầu từ kỳ đầu tiên)
    for ma, coc in (("P1", 2_500_000), ("P3", 5_600_000), ("P6", 2_500_000)):
        svc.duyet_nhap(ct, svc.de_xuat_hop_dong(ct, ma, f"{k4}-01", 12, coc, 5)["id"])
    # Cuộc trò chuyện 2: hai bản nháp còn chờ duyệt (thử duyệt ngay trong chat hoặc ở trang Chờ duyệt)
    so_p5 = svc.s.get(f"CT#{ct}", f"CHISO#{k1}#P5#dien")["gia_tri"] + 49
    n1 = svc.de_xuat_chi_so(ct, "P5", "dien", so_p5)
    n2 = svc.de_xuat_dieu_chinh(ct, "P6", "Thay bóng đèn hành lang", 50_000)
    p2 = phien.moi("Chỉ số phòng 5, cộng tiền phòng 6", svc.now().isoformat())
    p2["tin"] = [
        {"role": "user", "text": f"điện phòng 5 là {so_p5}, phòng 6 cộng 50k thay bóng đèn hành lang"},
        {"role": "assistant", "text": "Em đã soạn 2 bản nháp, anh/chị duyệt ngay bên dưới hoặc ở trang Chờ duyệt nhé.",
         "nhap": [{"id": n["id"], "mo_ta": n["mo_ta"], "loai": n["loai"]} for n in (n1, n2)]},
    ]
    phien.luu(svc.s, ct, p2)


KICH_BAN: dict[str, Callable[[Service, str], None]] = {"trong": _trong, "co_du_lieu": _co_du_lieu, "day_du": _day_du}


def _kiem_tra_kich_ban(kich_ban: str) -> None:
    if kich_ban not in KICH_BAN:
        raise LoiNghiepVu(f"Kịch bản không hợp lệ: {kich_ban} (có: {', '.join(sorted(KICH_BAN))})")


def dung_kich_ban(svc: Service, ct: str, kich_ban: str) -> None:
    _kiem_tra_kich_ban(kich_ban)
    KICH_BAN[kich_ban](svc, ct)


def xoa_du_lieu_nha_tro(svc: Service, ct: str) -> None:
    """Xóa dữ liệu của nhà trọ `ct`, kể cả khóa tra cứu mã hóa đơn và link hóa đơn. Giữ tài khoản đăng nhập và profile."""
    for hd in svc.hoa_dons(ct):
        svc.s.delete(f"MAHD#{hd['ma_hd']}", "-")
        svc.s.delete(f"TOKEN#{hd['token']}", "-")
    for sk in svc.s.keys(f"CT#{ct}"):
        if sk != "PROFILE":  # giữ lại để script bị ngắt giữa chừng vẫn chạy lại được; kịch bản ghi đè profile
            svc.s.delete(f"CT#{ct}", sk)


def tao_mat_khau() -> str:
    """12 ký tự, bỏ các ký tự dễ nhầm khi gõ lại từ giấy (l, i, o, 0, 1, dấu gạch)."""
    return "".join(secrets.choice("abcdefghjkmnpqrstuvwxyz23456789") for _ in range(12))


def tao_tai_khoan_thu(svc: Service, ten_dn: str, kich_ban: str) -> dict:
    """Tạo tài khoản thử nghiệm mới, hoặc làm mới dữ liệu nếu tên đã có (giữ `ct` và mật khẩu)."""
    _kiem_tra_kich_ban(kich_ban)  # báo lỗi trước khi ghi gì
    ten_dn = str(ten_dn).strip().lower()
    rec = svc.tai_khoan(ten_dn)
    if rec is None:
        mat_khau = tao_mat_khau()
        ct = svc.tao_tai_khoan(ten_dn, mat_khau, "")
        try:
            dung_kich_ban(svc, ct, kich_ban)
        except BaseException:  # cả Ctrl+C: không để lại tài khoản mà mật khẩu chưa từng được in
            # Mật khẩu chưa kịp in ra: trả lại tên để chạy lại là tạo mới được.
            xoa_du_lieu_nha_tro(svc, ct)
            svc.s.delete(f"CT#{ct}", "PROFILE")
            svc.s.delete(f"LOGIN#{ten_dn}", "-")
            raise
        return {"ct": ct, "ten_dang_nhap": ten_dn, "mat_khau": mat_khau, "lam_moi": False}
    ct = rec["ct"]
    if not (svc.s.get(f"CT#{ct}", "PROFILE") or {}).get("thu_nghiem"):
        raise LoiNghiepVu(f"Tài khoản {ten_dn} không phải tài khoản thử nghiệm, không làm mới")
    xoa_du_lieu_nha_tro(svc, ct)
    dung_kich_ban(svc, ct, kich_ban)
    return {"ct": ct, "ten_dang_nhap": ten_dn, "mat_khau": None, "lam_moi": True}


KIEU_GIA_LAP = ("dung_ma", "thieu", "gop", "khong_ma")


def tao_giao_dich_gia_lap(svc: Service, ct: str, kieu: str, phong: str | None = None) -> dict:
    """Dựng một giao dịch tiền về giả từ hóa đơn đang nợ. Chỉ dựng dữ liệu; người gọi đưa vào `payments.nhan_tien`."""
    if kieu not in KIEU_GIA_LAP:
        raise LoiNghiepVu("Kiểu giả lập không hợp lệ")
    no = svc.cong_no(ct)["chi_tiet"]
    if phong:
        ma_phong = chuan_hoa_ma_phong(phong)
        no = [x for x in no if x["phong"] == ma_phong]
    if not no:
        raise LoiNghiepVu("Không còn hóa đơn nào đang nợ để giả lập. Hãy lập hóa đơn kỳ mới trước.")
    x = sorted(no, key=lambda x: (x["ky"], x["phong"]), reverse=True)[0]
    ten = bo_dau(x["ten"] or "").upper()
    if kieu == "gop":
        theo_phong: dict[str, list[dict]] = {}
        for h in no:
            theo_phong.setdefault(h["phong"], []).append(h)
        nhieu = sorted((ds for ds in theo_phong.values() if len(ds) >= 2), key=lambda ds: ds[0]["phong"])
        if not nhieu:
            raise LoiNghiepVu("Chưa có phòng nào nợ từ 2 kỳ trở lên. Hãy lập hóa đơn tháng này trước, rồi giả lập trả gộp.")
        ds = sorted(nhieu[0], key=lambda h: h["ky"])[:2]
        ten = bo_dau(ds[0]["ten"] or "").upper()
        noi_dung, so_tien = f"{ds[0]['ma_hd']} {ds[1]['ma_hd']} {ten} chuyen khoan", ds[0]["con_no"] + ds[1]["con_no"]
    elif kieu == "khong_ma":
        noi_dung, so_tien = f"{ten} chuyen tien phong", x["con_no"]
    elif kieu == "thieu":
        noi_dung, so_tien = f"{x['ma_hd']} {ten} chuyen khoan", max(10_000, x["con_no"] - 200_000)
    else:
        noi_dung, so_tien = f"{x['ma_hd']} {ten} chuyen khoan", x["con_no"]
    return {"id": f"gialap-{uuid.uuid4().hex[:10]}", "nguon": "gia_lap", "ngan_hang": "MB Bank",
            "so_tk": "0000000000", "thoi_gian": K.now_vn().strftime("%Y-%m-%d %H:%M:%S"),
            "so_tien": so_tien, "noi_dung": noi_dung, "ma_tham_chieu": None}

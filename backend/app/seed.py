"""
Tài khoản thử nghiệm do đội tạo (script `scripts/tai_khoan_thu.py`), toàn bộ là dữ liệu giả.
- Mỗi kịch bản trong `KICH_BAN` điền dữ liệu ban đầu cho một nhà trọ:
  `trong` (nhà trọ trống) và `co_du_lieu` (6 phòng, 2 kỳ trước đã có chỉ số và hóa đơn,
  P2 còn nợ, P5 trả thiếu; kỳ hiện tại CHƯA có chỉ số).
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


KICH_BAN: dict[str, Callable[[Service, str], None]] = {"trong": _trong, "co_du_lieu": _co_du_lieu}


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
        except Exception:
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

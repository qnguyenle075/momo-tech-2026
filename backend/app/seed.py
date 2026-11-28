"""
Dữ liệu demo cho giám khảo: mỗi lần bấm "Dùng thử" tạo MỘT nhà trọ riêng, toàn bộ là dữ liệu giả.
- 6 phòng, 2 kỳ trước đã có chỉ số và hóa đơn (phần lớn đã thu, P2 còn nợ, P5 trả thiếu).
- Kỳ hiện tại CHƯA có chỉ số: giám khảo tự gửi ảnh đồng hồ, lập hóa đơn, giả lập tiền về.
"""

from __future__ import annotations

import uuid

from . import ky as K
from .service import Service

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
DIEN_DUNG = [[95, 102], [60, 58], [150, 162], [88, 91], [45, 47], [120, 118]]  # 2 kỳ trước

BANG_GIA = {
    "gia_phong": 2_500_000,
    "don_gia_dien": 3_500,
    "cach_tinh_nuoc": "theo_nguoi",
    "don_gia_nuoc": 100_000,
    "phi_co_dinh": [
        {"ten": "Wifi", "so_tien": 50_000, "theo_nguoi": False},
        {"ten": "Rác", "so_tien": 20_000, "theo_nguoi": True},
    ],
    "lam_tron_boi_so": 1000,
    "kieu_lam_tron": "gan_nhat",
}


def tao_demo(svc: Service, ct: str) -> None:
    svc.luu_profile(ct, {
        "ct": ct, "ten": "Nhà trọ Demo Hoa Mai", "demo": True,
        "ngan_hang": {"bin": "970422", "ten_ngan_hang": "MB Bank", "so_tk": "0000000000", "ten_tk": "NHA TRO DEMO"},
        "bang_gia": BANG_GIA,
    })
    k_nay = svc.ky_hien_tai()
    k1 = K.ky_truoc(k_nay)
    k2 = K.ky_truoc(k1)
    for i, ((ten, sdt, n), dau) in enumerate(zip(NGUOI_THUE, DIEN_DAU), start=1):
        svc.luu_phong(ct, {"ma": f"P{i}", "so_nguoi": n, "ten_nguoi_thue": ten, "sdt": sdt,
                           "gia_phong": 2_800_000 if i == 3 else None, "chi_so_dau": {"dien": dau, "nuoc": 0}})
        so = dau
        for ky, dung in zip((k2, k1), DIEN_DUNG[i - 1]):
            so += dung
            svc.s.put(f"CT#{ct}", f"CHISO#{ky}#P{i}#dien", {"ky": ky, "ma": f"P{i}", "loai": "dien", "gia_tri": so})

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
                "id": f"demo-{uuid.uuid4().hex[:10]}", "nguon": "demo", "ngan_hang": "MB Bank",
                "so_tk": "0000000000", "thoi_gian": f"{ky}-05 09:00:00", "so_tien": so_tien,
                "noi_dung": f"{hd['ma_hd']} {hd['ten_nguoi_thue']} chuyen tien phong", "ma_tham_chieu": None,
            })

"""
Ngữ cảnh dữ liệu cho agent.

Trước đây agent chỉ biết tên phòng + bảng giá nên không trả lời được "phòng 3 chốt số chưa?",
"còn gì chưa duyệt?", "có tiền về chưa?" và hay đoán. Module này cung cấp:
- `anh_chup`: bản tóm tắt sổ trọ MỚI NHẤT đưa vào system prompt mỗi lượt (ngắn, giới hạn số dòng).
- Các hàm tra cứu chi tiết cho tool: `xem_phong`, `xem_ban_nhap`, `xem_giao_dich`, `xem_hoa_don_ky`.
Tất cả chỉ ĐỌC dữ liệu; số tiền lấy nguyên từ DB, không tính lại.
"""

from __future__ import annotations

from . import ky as K
from .service import Service, chuan_hoa_ma_phong

MAX_PHONG = 40
MAX_NHAP = 10
MAX_GD = 5


def _vnd(n: int) -> str:
    return f"{int(n):,}".replace(",", ".") + "đ"


def _no_theo_phong(svc: Service, ct: str) -> dict[str, int]:
    no: dict[str, int] = {}
    for h in svc.hoa_dons(ct):
        if h["tong"] > h["da_thu"]:
            no[h["phong"]] = no.get(h["phong"], 0) + h["tong"] - h["da_thu"]
    return no


def anh_chup(svc: Service, ct: str) -> str:
    ky = svc.ky_hien_tai()
    no = _no_theo_phong(svc, ct)
    dong = []
    phongs = svc.phongs(ct)
    for r in phongs[:MAX_PHONG]:
        ma = r["ma"]
        if not r.get("ten_nguoi_thue"):
            dong.append(f"- {ma}: trống")
            continue
        truoc = svc.moc_truoc(ct, ky, ma, "dien")
        nay = svc.chi_so(ct, ky, ma, "dien")
        dien = (f"điện kỳ trước {truoc if truoc is not None else 'CHƯA CÓ chỉ số đầu'}, "
                + (f"kỳ này {nay} (đã chốt, dùng {nay - truoc} số)" if nay is not None and truoc is not None
                   else f"kỳ này {nay} (đã chốt)" if nay is not None else "kỳ này CHƯA chốt"))
        dong.append(f"- {ma}: {r['ten_nguoi_thue']}, {r.get('so_nguoi', 1)} người; {dien}"
                    + (f"; còn nợ {_vnd(no[ma])}" if no.get(ma) else "; không nợ"))
    if len(phongs) > MAX_PHONG:
        dong.append(f"- … và {len(phongs) - MAX_PHONG} phòng nữa (dùng xem_phong để tra)")

    nhaps = svc.nhaps(ct)
    ds_nhap = [f"- {n['mo_ta']}" for n in nhaps[:MAX_NHAP]] or ["- (không có)"]
    if len(nhaps) > MAX_NHAP:
        ds_nhap.append(f"- … và {len(nhaps) - MAX_NHAP} bản nháp nữa")

    gd_cho = [g for g in svc.giao_dichs(ct) if g.get("trang_thai") == "chua_khop"]
    ds_gd = [f"- {g['thoi_gian']}: {_vnd(g['so_tien'])} \"{g['noi_dung']}\"" for g in gd_cho[:MAX_GD]] or ["- (không có)"]

    kys = sorted({h["ky"] for h in svc.hoa_dons(ct)})
    if kys:
        hds = svc.hoa_dons(ct, kys[-1])
        thu = f"{K.ten_ky(kys[-1])}: {len(hds)} hóa đơn, đã thu {_vnd(sum(h['da_thu'] for h in hds))} / {_vnd(sum(h['tong'] for h in hds))}"
    else:
        thu = "chưa lập hóa đơn nào"

    return (
        f"SỔ TRỌ HIỆN TẠI (dữ liệu thật, cập nhật đến lúc này; kỳ hiện tại {ky}):\n"
        + ("\n".join(dong) if dong else "- chưa có phòng nào")
        + f"\nBản nháp đang chờ chủ trọ duyệt ({len(nhaps)}):\n" + "\n".join(ds_nhap)
        + f"\nTiền về chưa khớp được hóa đơn ({len(gd_cho)}):\n" + "\n".join(ds_gd)
        + f"\nHóa đơn kỳ gần nhất: {thu}."
    )


# ---------- tra cứu chi tiết (tool) ----------

def xem_phong(svc: Service, ct: str, phong) -> dict:
    ma = chuan_hoa_ma_phong(phong)
    r = svc.phong(ct, ma)
    ky = svc.ky_hien_tai()
    lich_su = []
    k = ky
    for _ in range(6):  # 6 kỳ gần nhất
        d = svc.chi_so(ct, k, ma, "dien")
        n = svc.chi_so(ct, k, ma, "nuoc")
        if d is not None or n is not None:
            lich_su.append({"ky": k, "dien": d, "nuoc": n})
        k = K.ky_truoc(k)
    hds = sorted((h for h in svc.hoa_dons(ct) if h["phong"] == ma), key=lambda h: h["ky"], reverse=True)
    return {
        "phong": ma,
        "ten_nguoi_thue": r.get("ten_nguoi_thue"), "sdt": r.get("sdt"), "so_nguoi": r.get("so_nguoi"),
        "gia_phong_rieng": r.get("gia_phong"),
        "chi_so_dien_ky_truoc": svc.moc_truoc(ct, ky, ma, "dien"),
        "chi_so_dien_ky_nay": svc.chi_so(ct, ky, ma, "dien"),
        "lich_su_chi_so_da_duyet": lich_su,
        "cong_tru_ky_nay": [{"mo_ta": d["mo_ta"], "so_tien": d["so_tien"]} for d in svc.dieu_chinhs(ct, ky, ma)],
        "hoa_don": [{"ky": h["ky"], "tong": h["tong"], "da_thu": h["da_thu"], "con_lai": h["tong"] - h["da_thu"],
                     "trang_thai": h["trang_thai"]} for h in hds[:6]],
    }


def xem_ban_nhap(svc: Service, ct: str) -> dict:
    ds = svc.nhaps(ct)
    return {"so_ban_nhap": len(ds),
            "ban_nhap": [{"loai": n["loai"], "mo_ta": n["mo_ta"], "canh_bao": [c["thong_diep"] for c in n["canh_bao"]]}
                         for n in ds[:20]],
            "ghi_chu": "Bản nháp chưa có hiệu lực; chủ trọ duyệt ở trang Chờ duyệt."}


def xem_giao_dich(svc: Service, ct: str, chi_chua_khop: bool = False) -> dict:
    ds = svc.giao_dichs(ct)
    if chi_chua_khop:
        ds = [g for g in ds if g.get("trang_thai") == "chua_khop"]
    return {"so_giao_dich": len(ds),
            "giao_dich": [{"thoi_gian": g["thoi_gian"], "so_tien": g["so_tien"], "noi_dung": g["noi_dung"],
                           "trang_thai": g.get("trang_thai"), "hoa_don": g.get("hoa_don", []), "ghi_chu": g.get("ghi_chu", "")}
                          for g in ds[:15]]}


def xem_hoa_don_ky(svc: Service, ct: str, ky: str | None) -> dict:
    kys = sorted({h["ky"] for h in svc.hoa_dons(ct)})
    ky = ky if ky in kys else (kys[-1] if kys else None)  # kỳ chưa có hóa đơn → kỳ gần nhất có
    if ky is None:
        return {"loi": "Chưa lập hóa đơn nào"}
    hds = sorted(svc.hoa_dons(ct, ky), key=lambda h: int(h["phong"][1:]))
    return {"ky": ky, "cac_ky_co_hoa_don": kys,
            "tong_phai_thu": sum(h["tong"] for h in hds), "tong_da_thu": sum(h["da_thu"] for h in hds),
            "hoa_don": [{"phong": h["phong"], "ten": h.get("ten_nguoi_thue"), "tong": h["tong"], "da_thu": h["da_thu"],
                         "trang_thai": h["trang_thai"]} for h in hds]}


def tom_tat_ket_qua(name: str, out: dict) -> str:
    """Một dòng tóm tắt việc agent đã làm trong lượt, lưu vào lịch sử để lượt sau nhớ."""
    if "loi" in out:
        return f"{name}: lỗi ({str(out['loi'])[:80]})"
    if "da_tao_ban_nhap" in out:
        return f"tạo bản nháp: {out['da_tao_ban_nhap']}"
    if name == "tra_cuu_cong_no":
        return f"tra công nợ: {out.get('so_phong_no')} khoản, tổng {out.get('tong_no')}"
    if name == "xem_hoa_don":
        return f"xem hóa đơn {out.get('phong')} {out.get('ky')}: tổng {out.get('tong')}, còn {out.get('con_lai')}"
    if name == "xem_phong":
        return f"xem phòng {out.get('phong')}: điện kỳ trước {out.get('chi_so_dien_ky_truoc')}, kỳ này {out.get('chi_so_dien_ky_nay')}"
    if name == "xem_hoa_don_ky":
        return f"xem hóa đơn {out.get('ky')}: đã thu {out.get('tong_da_thu')}/{out.get('tong_phai_thu')}"
    return name

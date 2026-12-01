"""
Ngữ cảnh dữ liệu cho agent (và hóa đơn dự kiến cho giao diện).

Trước đây agent chỉ biết tên phòng + bảng giá dạng JSON, không thấy nước, chỉ số đầu, phí, bản nháp đang chờ…
nên hỏi đi hỏi lại thứ đã có hoặc đoán. Module này cung cấp:
- `anh_chup`: bản tóm tắt sổ trọ MỚI NHẤT đưa vào system prompt mỗi lượt: từng phòng có ĐIỆN và NƯỚC
  (mốc kỳ trước / chỉ số đầu, kỳ này), khoản cộng trừ, hóa đơn dự kiến hoặc lý do chưa tính được, nợ;
  bản nháp đang chờ (kể cả nháp nhập chỉ số đầu); tiền về chưa khớp.
- `bang_gia_de_doc`, `du_kien_hoa_don`: dùng chung cho agent và API /api/state.
- Hàm tra cứu chi tiết cho tool: `xem_phong`, `xem_ban_nhap`, `xem_giao_dich`, `xem_hoa_don_ky`.
Tất cả chỉ ĐỌC; tiền do `billing` tính (qua service.tinh_cho_phong), không tính lại ở đây.
"""

from __future__ import annotations

from . import ky as K
from .service import LoiNghiepVu, Service, chuan_hoa_ma_phong, chuan_hoa_phi, mo_ta_phi

MAX_PHONG = 40
MAX_NHAP = 10
MAX_GD = 5
TEN_LOAI = {"dien": "điện", "nuoc": "nước"}


def _vnd(n: int) -> str:
    return f"{int(n):,}".replace(",", ".") + "đ"


def nuoc_theo_khoi(svc: Service, ct: str) -> bool:
    bg = svc.profile(ct).get("bang_gia") or {}
    return bg.get("cach_tinh_nuoc") == "theo_khoi"


def bang_gia_de_doc(bg: dict | None) -> str:
    if not bg:
        return "chưa thiết lập"
    nuoc = (f"nước {_vnd(bg['don_gia_nuoc'])}/khối (theo đồng hồ, cần chốt số nước)" if bg.get("cach_tinh_nuoc") == "theo_khoi"
            else f"nước {_vnd(bg['don_gia_nuoc'])}/người (không cần đồng hồ nước)")
    phi = [mo_ta_phi(p) + (" (nhân số lượng khai riêng từng phòng)" if chuan_hoa_phi(p)["tinh_theo"] == "so_luong" else "")
           for p in bg.get("phi_co_dinh") or []]
    lam_tron = bg.get("lam_tron_boi_so") or 1
    return "; ".join([f"phòng {_vnd(bg['gia_phong'])}/tháng", f"điện {_vnd(bg['don_gia_dien'])}/số", nuoc, *phi]
                     + ([f"làm tròn đến {_vnd(lam_tron)}"] if lam_tron > 1 else []))


def du_kien_hoa_don(svc: Service, ct: str, ky: str, ma: str) -> dict:
    """Hóa đơn kỳ `ky` của phòng nếu tính được ngay bây giờ (đã có đủ chỉ số), hoặc lý do chưa tính được."""
    try:
        hd, ly_do = svc.tinh_cho_phong(ct, ky, ma)
    except LoiNghiepVu as e:
        return {"tinh_duoc": False, "ly_do": str(e)}
    if hd is None:
        return {"tinh_duoc": False, "ly_do": svc.ly_do_day_du(ct, ky, ma, ly_do)}
    return {"tinh_duoc": True, "tong": hd.tong, "dong": [{"mo_ta": d.mo_ta, "thanh_tien": d.thanh_tien} for d in hd.dong]}


def _nguon_moc(svc: Service, ct: str, ky: str, ma: str, loai: str) -> str:
    """Mốc lấy từ kỳ nào: 'chốt tháng X' hoặc 'chỉ số đầu' (phòng mới) — để mô hình không hỏi lại 'lần chốt cuối'."""
    k = ky
    for _ in range(24):
        k = K.ky_truoc(k)
        if svc.chi_so(ct, k, ma, loai) is not None:
            return f"số chốt {K.ten_ky(k)}"
    return "chỉ số đầu"


def _dong_chi_so(svc: Service, ct: str, ky: str, ma: str, loai: str) -> str:
    moc = svc.moc_truoc(ct, ky, ma, loai)
    nay = svc.chi_so(ct, ky, ma, loai)
    ten = TEN_LOAI[loai]
    if moc is None:
        moc_s = "mốc CHƯA CÓ (cần chỉ số đầu)"
    else:
        moc_s = f"mốc {moc} ({_nguon_moc(svc, ct, ky, ma, loai)}, đã đủ để tính)"
    if nay is None:
        cho = svc.chi_so_cho_duyet(ct, ky, ma, loai)
        if cho is not None:
            return f"{ten}: {moc_s} → số mới kỳ này {cho} ĐANG CHỜ DUYỆT (chưa có hiệu lực)"
        return f"{ten}: {moc_s} → số mới kỳ này CHƯA CÓ"
    return f"{ten}: {moc_s} → số mới kỳ này {nay}" + (f" (dùng {nay - moc})" if moc is not None else "")


def anh_chup(svc: Service, ct: str) -> str:
    ky = svc.ky_hien_tai()
    co_nuoc = nuoc_theo_khoi(svc, ct)
    no: dict[str, int] = {}
    for h in svc.hoa_dons(ct):
        if h["tong"] > h["da_thu"]:
            no[h["phong"]] = no.get(h["phong"], 0) + h["tong"] - h["da_thu"]
    # chỉ hóa đơn tháng của người đang ở (hóa đơn riêng / của người thuê cũ có khóa riêng "sk")
    hd_ky_nay = {h["phong"]: h for h in svc.hoa_dons(ct, ky) if not h.get("sk")}

    dong = []
    phongs = svc.phongs(ct)
    phi_sl = [f for f in map(chuan_hoa_phi, (svc.profile(ct).get("bang_gia") or {}).get("phi_co_dinh") or [])
              if f["tinh_theo"] == "so_luong"]
    for r in phongs[:MAX_PHONG]:
        ma = r["ma"]
        if not r.get("ten_nguoi_thue"):
            dong.append(f"- {ma}: trống")
            continue
        phan = [f"{r['ten_nguoi_thue']}, {r.get('so_nguoi', 1)} người"]
        if r.get("gia_phong"):
            phan.append(f"giá phòng riêng {_vnd(r['gia_phong'])}")
        for f in phi_sl:
            n = (r.get("so_luong_phi") or {}).get(f["ten"])
            phan.append(f"{f['ten']}: {n} {f['don_vi']}" if n is not None else f"{f['ten']}: CHƯA KHAI số {f['don_vi']} (đang tính 0)")
        phan.append(_dong_chi_so(svc, ct, ky, ma, "dien"))
        if co_nuoc:
            phan.append(_dong_chi_so(svc, ct, ky, ma, "nuoc"))
        for k, ten_k in ((ky, "kỳ này"), (K.ky_sau(ky), "để sang tháng sau")):
            dcs = svc.dieu_chinhs(ct, k, ma)
            if dcs:
                phan.append(f"cộng/trừ {ten_k}: " + ", ".join(f"{d['mo_ta']} {'+' if d['so_tien'] > 0 else ''}{_vnd(d['so_tien'])}" for d in dcs))
        if ma in hd_ky_nay:
            h = hd_ky_nay[ma]
            tt = {"da_thu": "đã thu đủ", "thu_mot_phan": f"đã thu {_vnd(h['da_thu'])}", "chua_thu": "chưa thu"}.get(h["trang_thai"], "")
            phan.append(f"ĐÃ LẬP hóa đơn kỳ này {_vnd(h['tong'])} ({tt}, mã {h['ma_hd']}) — không lập lại")
        else:
            dk = du_kien_hoa_don(svc, ct, ky, ma)
            # Lỗi thật 30/11: mô hình đọc số dự kiến rồi báo "hóa đơn P1 là 3.723.000đ" + tự chế link thanh toán,
            # trong khi hóa đơn CHƯA lập (trang Hóa đơn trống) → ghi rõ đây chỉ là số dự kiến
            phan.append(f"CHƯA LẬP hóa đơn kỳ này (chỉ là số DỰ KIẾN nếu lập bây giờ: {_vnd(dk['tong'])}; chưa có mã QR, "
                        "muốn gửi người thuê thì phải lập hóa đơn và chủ trọ duyệt)"
                        if dk["tinh_duoc"] else f"chưa lập được hóa đơn kỳ này: {dk['ly_do']}")
        phan.append(f"còn nợ {_vnd(no[ma])}" if no.get(ma) else "không nợ")
        dong.append(f"- {ma}: " + "; ".join(phan))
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
        f"SỔ TRỌ HIỆN TẠI (dữ liệu thật trong hệ thống, cập nhật đến lúc này; kỳ đang thu {K.ten_ky(ky)}, mọi chữ 'kỳ này' bên dưới là kỳ đó):\n"
        f"Bảng giá: {bang_gia_de_doc(svc.profile(ct).get('bang_gia'))}.\n"
        + ("\n".join(dong) if dong else "- chưa có phòng nào")
        + f"\nBản nháp đang chờ chủ trọ duyệt, CHƯA có hiệu lực ({len(nhaps)}):\n" + "\n".join(ds_nhap)
        + f"\nTiền về chưa khớp được hóa đơn ({len(gd_cho)}):\n" + "\n".join(ds_gd)
        + f"\nHóa đơn kỳ gần nhất: {thu}."
    )


# ---------- tra cứu chi tiết (tool) ----------

def xem_phong(svc: Service, ct: str, phong) -> dict:
    ma = chuan_hoa_ma_phong(phong)
    r = svc.phong(ct, ma)
    ky = svc.ky_hien_tai()
    # Mỗi kỳ: CHỈ SỐ đồng hồ cuối kỳ và LƯỢNG ĐÃ DÙNG (lỗi thật benchmark 30/11: hỏi "tháng trước dùng bao nhiêu số"
    # mà mô hình đọc chỉ số đồng hồ 12.180 thay vì lượng dùng 58)
    lich_su = []
    k = ky
    for _ in range(6):  # 6 kỳ gần nhất
        ky_s = {"ky": k, "ten_ky": K.ten_ky(k)}
        for loai in ("dien", "nuoc"):
            v = svc.chi_so(ct, k, ma, loai)
            if v is not None:
                moc = svc.moc_truoc(ct, k, ma, loai)
                ky_s[f"chi_so_dong_ho_{loai}"] = v
                ky_s[f"so_{loai}_da_dung"] = v - moc if moc is not None else None
        if len(ky_s) > 2:
            lich_su.append(ky_s)
        k = K.ky_truoc(k)
    hds = sorted((h for h in svc.hoa_dons(ct) if h["phong"] == ma), key=lambda h: h["ky"], reverse=True)
    dau = r.get("chi_so_dau") or {}
    return {
        "phong": ma,
        # KHÔNG đưa số điện thoại cho AI (không cần, và chat có thể chạy trên mô hình ngoài AWS)
        "ten_nguoi_thue": r.get("ten_nguoi_thue"), "co_sdt": bool(r.get("sdt")), "so_nguoi": r.get("so_nguoi"),
        "gia_phong_rieng": r.get("gia_phong"),
        "so_luong_phi": r.get("so_luong_phi") or {},
        "phi_chua_khai_so_luong": svc.thieu_so_luong_phi(ct, r),
        "chi_so_dau_da_nhap": {"dien": dau.get("dien"), "nuoc": dau.get("nuoc"),
                               "ghi_chu": "null = chưa nhập (chưa duyệt bản nháp nào đặt chỉ số đầu)"},
        "moc_ky_truoc": {"dien": svc.moc_truoc(ct, ky, ma, "dien"), "nuoc": svc.moc_truoc(ct, ky, ma, "nuoc")},
        "chi_so_ky_nay": {"dien": svc.chi_so(ct, ky, ma, "dien"), "nuoc": svc.chi_so(ct, ky, ma, "nuoc")},
        "nuoc_tinh_theo": "khoi (cần đồng hồ nước)" if nuoc_theo_khoi(svc, ct) else "nguoi (không cần đồng hồ nước)",
        "lich_su_chi_so_da_duyet": lich_su,
        "ghi_chu": "so_*_da_dung = lượng ĐÃ DÙNG trong kỳ (trả lời câu 'dùng bao nhiêu'); chi_so_dong_ho_* = số trên đồng hồ cuối kỳ",
        "cong_tru_ky_nay": [{"mo_ta": d["mo_ta"], "so_tien": d["so_tien"]} for d in svc.dieu_chinhs(ct, ky, ma)],
        "hoa_don_du_kien_ky_nay": du_kien_hoa_don(svc, ct, ky, ma),
        "ban_nhap_dang_cho_cua_phong": [n["mo_ta"] for n in svc.nhaps(ct) if (n.get("payload") or {}).get("ma") == ma],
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
                         "trang_thai": h["trang_thai"], **({"hoa_don_rieng": h.get("mo_ta")} if h.get("rieng") else {}),
                         **({"nguoi_thue_cu": True} if h.get("nguoi_cu") else {})}
                        for h in hds]}


# Tên việc bằng tiếng Việt cho ghi chú lịch sử: KHÔNG để tên hàm vào lịch sử, vì mô hình chép lại nguyên văn
# cho chủ trọ (lỗi thật 30/11: câu trả lời bị bộ lọc thay bằng "Em chưa làm được yêu cầu này").
TEN_VIEC = {
    "tao_nha_tro": "thiết lập nhà trọ", "ghi_chi_so": "ghi chỉ số", "cap_nhat_phong": "cập nhật phòng",
    "cai_tai_khoan_ngan_hang": "cài tài khoản ngân hàng", "them_dieu_chinh": "thêm khoản cộng/trừ",
    "lap_hoa_don": "lập hóa đơn", "tra_cuu_cong_no": "tra công nợ", "tra_cuu_doanh_thu": "tra doanh thu",
    "xem_phong": "xem phòng", "xem_ban_nhap": "xem bản nháp", "xem_giao_dich": "xem tiền về",
    "xem_hoa_don_ky": "xem hóa đơn cả kỳ", "xem_hoa_don": "xem hóa đơn", "sua_bang_gia": "sửa bảng giá",
    "ghi_thu_tien": "ghi thu tiền", "huy_ghi_thu": "hủy ghi thu", "tao_hoa_don_rieng": "lập hóa đơn riêng",
    "soan_hop_dong": "soạn hợp đồng",
}


def tom_tat_ket_qua(name: str, out: dict) -> str:
    """Một dòng tóm tắt việc agent đã làm trong lượt, lưu vào lịch sử để lượt sau nhớ."""
    ten = TEN_VIEC.get(name, "tra cứu")
    if "loi" in out:
        loi = str(out["loi"]).split(". ")[0]  # câu đầu: lý do; phần sau là chỉ dẫn cho mô hình
        return f"{ten}: KHÔNG làm được ({loi[:120]})"
    if "da_tao_ban_nhap" in out:
        nhap = out["da_tao_ban_nhap"]
        return "tạo bản nháp: " + ("; ".join(nhap) if isinstance(nhap, list) else str(nhap))
    if name == "tra_cuu_cong_no":
        return f"tra công nợ: {out.get('so_phong_no')} khoản, tổng {_vnd(out.get('tong_no') or 0)}"
    if name == "xem_hoa_don":
        return f"xem hóa đơn {out.get('phong')} {out.get('ky')}: tổng {_vnd(out.get('tong') or 0)}, còn {_vnd(out.get('con_lai') or 0)}"
    if name == "xem_phong":
        moc, nay = out.get("moc_ky_truoc") or {}, out.get("chi_so_ky_nay") or {}
        return (f"xem phòng {out.get('phong')}: điện mốc {moc.get('dien')} → kỳ này {nay.get('dien')}; "
                f"nước mốc {moc.get('nuoc')} → kỳ này {nay.get('nuoc')}")
    if name == "xem_hoa_don_ky":
        return f"xem hóa đơn {out.get('ky')}: đã thu {_vnd(out.get('tong_da_thu') or 0)}/{_vnd(out.get('tong_phai_thu') or 0)}"
    return ten

"""
Nghiệp vụ: nhà trọ, phòng, chỉ số, bản nháp, hóa đơn, thanh toán.

Quy tắc (PROJECT.md mục 4):
- Mọi phép tính tiền đi qua `billing`. Service chỉ lấy dữ liệu và lưu kết quả.
- Mọi thay đổi do AI đề xuất được lưu thành BẢN NHÁP; chỉ áp dụng khi chủ trọ duyệt (`duyet_nhap`).

Sơ đồ khóa (pk / sk):
  CT#{ct} / PROFILE                      thông tin chủ trọ, bảng giá, tài khoản ngân hàng
  CT#{ct} / PHONG#{ma}                   phòng
  CT#{ct} / CHISO#{ky}#{ma}#{loai}       chỉ số đã duyệt
  CT#{ct} / DC#{ky}#{ma}#{id}            khoản điều chỉnh đã duyệt
  CT#{ct} / HD#{ky}#{ma}                 hóa đơn
  CT#{ct} / NHAP#{id}                    bản nháp chờ duyệt
  CT#{ct} / GD#{id}                      giao dịch tiền về (SePay / giả lập / tay)
  CT#{ct} / XULY#{gd_id}                 giữ chỗ trước khi ghi thu một giao dịch (chống ghi thu hai lần)
  CT#{ct} / CHAT                         lịch sử hội thoại gần nhất
  MAHD#{ma_hd} / -     TOKEN#{token} / -     ACCT#{so_tk} / -     LOGIN#{username} / -
"""

from __future__ import annotations

import re
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime
from typing import Callable

import billing
from billing import BangGia, BillingError, CachTinhNuoc, ChiSo, DauVaoHoaDon, DieuChinh, KieuLamTron, PhiCoDinh

from . import auth
from . import ky as K
from .ngan_hang import bo_dau, tim_ngan_hang
from .store import Store


class LoiNghiepVu(Exception):
    """Lỗi hiển thị được cho người dùng."""


class PhiChuaTheoSoLuong(LoiNghiepVu):
    """Khai số lượng cho một khoản phí đang tính theo phòng/người. `phi` = khoản phí đó (để agent tự đề xuất đổi)."""

    def __init__(self, msg: str, phi: dict) -> None:
        super().__init__(msg)
        self.phi = phi


LOAI_CHI_SO = ("dien", "nuoc")
TEN_LOAI = {"dien": "điện", "nuoc": "nước"}
# Cảnh báo khiến số đọc TỪ ẢNH bị từ chối (thường do mô hình đọc sót hoặc thừa chữ số)
VO_LY = ("CHI_SO_GIAM", "TANG_DOT_BIEN")


def vnd(n: int) -> str:
    """2873000 → "2.873.000đ" (cách viết tiền của Việt Nam)."""
    return f"{int(n):,}".replace(",", ".") + "đ"


def _id() -> str:
    return uuid.uuid4().hex[:12]


def _pk(ct: str) -> str:
    return f"CT#{ct}"


TINH_THEO = ("phong", "nguoi", "so_luong")


def _khoa(ten) -> str:
    """Tên phí để so khớp: bỏ dấu, chữ thường, bỏ khoảng trắng ("Gửi xe" == "gui xe" == "GửiXe")."""
    return re.sub(r"\s+", "", bo_dau(str(ten or ""))).lower()


# Đơn vị chủ trọ nói → cách tính. Mọi đơn vị khác (chiếc, xe, cái, con, bình...) = nhân số lượng khai riêng từng phòng.
_DV_NGUOI = {"nguoi", "dau nguoi", "dau", "ng", "khau", "nhan khau"}
_DV_PHONG = {"phong", "can", "can ho", "thang", "phong/thang", "ho"}


def _dv_chuan(dv) -> str:
    """'mỗi người/tháng' → 'nguoi'; '1 chiếc' → 'chiec'; 'tháng' → 'thang' (= mỗi phòng mỗi tháng)."""
    tu = [t for t in re.findall(r"[a-z]+", bo_dau(str(dv or "")).lower()) if t not in ("moi", "mot", "tren", "cho")]
    if len(tu) > 1 and tu[-1] == "thang":
        tu = tu[:-1]
    return " ".join(tu)


def chuan_hoa_phi(f: dict) -> dict:
    """
    Một khoản phí cố định trong bảng giá (ngoài điện, nước), chủ trọ tự đặt tùy ý. Cách tính:
    phong (mỗi phòng 1 lần) | nguoi (× số người) | so_luong (× số lượng khai riêng từng phòng: xe, máy lạnh, thú cưng...).
    ĐƠN VỊ chủ trọ nói quyết định cách tính (mô hình hay điền nhầm tinh_theo): "người" → nguoi, "phòng" → phong,
    đơn vị khác ("chiếc", "xe", "cái") → so_luong. Không có đơn vị thì theo tinh_theo; dữ liệu cũ chỉ có theo_nguoi vẫn đọc được.
    """
    ten = re.sub(r"\s+", " ", str(f.get("ten") or "")).strip()[:40]
    if not ten:
        raise LoiNghiepVu("Khoản phí thiếu tên")
    dv = _dv_chuan(f.get("don_vi"))
    if dv in _DV_NGUOI:
        theo = "nguoi"
    elif dv in _DV_PHONG:
        theo = "phong"
    elif dv:
        theo = "so_luong"
    else:
        theo = f.get("tinh_theo") or ("nguoi" if f.get("theo_nguoi") else "phong")
    if theo not in TINH_THEO:
        raise LoiNghiepVu(f"Phí {ten}: cách tính phải là theo phòng, theo người hoặc theo số lượng")
    so_tien = int(f["so_tien"])
    if so_tien < 0:
        raise LoiNghiepVu(f"Phí {ten} không được âm")
    don_vi = None
    if theo == "so_luong":
        don_vi = re.sub(r"^(mỗi|một|1)\s+", "", str(f.get("don_vi") or "chiếc").strip(), flags=re.I)[:12] or "chiếc"
    return {"ten": ten, "so_tien": so_tien, "tinh_theo": theo, "theo_nguoi": theo == "nguoi", "don_vi": don_vi}


def _khop_ten_phi(ten, phis: list[dict]) -> list[dict]:
    """Khớp tên trùng hẳn trước; không có thì khớp theo từ ("xe máy" → "Gửi xe máy", không nhầm "Gửi xe đạp")."""
    k = _khoa(ten)
    khop = [f for f in phis if k and _khoa(f["ten"]) == k]
    if khop:
        return khop
    # Cùng một khoản khi từ của tên này nằm TRỌN trong tên kia ("xe máy" ⊂ "Tiền xe máy", "máy lạnh" ⊂ "điều hòa máy lạnh").
    # Chỉ chung MỘT từ thì KHÔNG khớp ("xe đạp" ≠ "Gửi xe máy") — nếu không, thêm phí xe đạp sẽ ghi đè phí xe máy.
    tu = _tu_khoa(ten)
    if not tu:
        return []
    diem = [(len(tu & _tu_khoa(f["ten"])), f) for f in phis
            if _tu_khoa(f["ten"]) and (tu <= _tu_khoa(f["ten"]) or _tu_khoa(f["ten"]) <= tu)]
    cao = max((d for d, _ in diem), default=0)
    return [f for d, f in diem if cao and d == cao]


_TU_CHUNG = {"gui", "phi", "tien", "giu", "su", "dung", "thue", "moi", "mot"}


def _tu_khoa(ten) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", bo_dau(str(ten or "")).lower())) - _TU_CHUNG


def mo_ta_phi(f: dict) -> str:
    f = chuan_hoa_phi(f)
    don_vi = {"phong": "phòng", "nguoi": "người", "so_luong": f["don_vi"]}[f["tinh_theo"]]
    return f"{f['ten']} {vnd(f['so_tien'])}/{don_vi}"


def bang_gia_tu_dict(d: dict) -> BangGia:
    phi = [chuan_hoa_phi(p) for p in d.get("phi_co_dinh") or []]
    return BangGia(
        gia_phong=int(d["gia_phong"]),
        don_gia_dien=int(d["don_gia_dien"]),
        cach_tinh_nuoc=CachTinhNuoc(d["cach_tinh_nuoc"]),
        don_gia_nuoc=int(d["don_gia_nuoc"]),
        phi_co_dinh=tuple(
            PhiCoDinh(p["ten"], p["so_tien"], p["tinh_theo"] == "nguoi", p["tinh_theo"] == "so_luong", p["don_vi"] or "chiếc")
            for p in phi
        ),
        lam_tron_boi_so=int(d.get("lam_tron_boi_so", 1)),
        kieu_lam_tron=KieuLamTron(d.get("kieu_lam_tron", "gan_nhat")),
    )


def chuan_hoa_ma_phong(v) -> str:
    so = "".join(ch for ch in str(v) if ch.isdigit())
    if not so:
        raise LoiNghiepVu(f"Không hiểu mã phòng '{v}'")
    return f"P{int(so)}"


class Service:
    def __init__(self, store: Store, now: Callable[[], datetime] = K.now_vn) -> None:
        self.s = store
        self.now = now
        self._tl = threading.local()

    # ---------- cơ bản ----------

    def ky_hien_tai(self) -> str:
        """Kỳ ĐANG THU (không phải tháng theo lịch): đầu tháng 12 vẫn là kỳ tháng 11 — xem ky.ky_thu."""
        return K.ky_thu(self.now())

    def thang_lich(self) -> str:
        return K.ky_cua(self.now())

    def profile(self, ct: str) -> dict:
        p = self.s.get(_pk(ct), "PROFILE")
        if p is None:
            raise LoiNghiepVu("Không tìm thấy nhà trọ")
        return p

    def luu_profile(self, ct: str, p: dict) -> None:
        self.s.put(_pk(ct), "PROFILE", p)

    # ---------- tài khoản ----------

    def tao_tai_khoan(self, ten_dn: str, mat_khau: str, ten_nha_tro: str) -> str:
        """Tạo tài khoản đăng nhập + profile nhà trọ trống. Trả `ct`."""
        ten_dn, mat_khau = str(ten_dn).strip().lower(), str(mat_khau)
        if not re.fullmatch(r"[a-z0-9_.]{3,30}", ten_dn) or len(mat_khau) < 8:
            raise LoiNghiepVu("Tên đăng nhập 3–30 ký tự (a-z, 0-9, _ .) và mật khẩu ít nhất 8 ký tự")
        ct = _id()
        if not self.s.put_if_absent(f"LOGIN#{ten_dn}", "-", {"ct": ct, "mk": auth.hash_mat_khau(mat_khau)}):
            raise LoiNghiepVu("Tên đăng nhập đã có người dùng")
        self.luu_profile(ct, {"ct": ct, "ten": str(ten_nha_tro)[:80], "ngan_hang": None, "bang_gia": None,
                              "ten_dang_nhap": ten_dn})
        return ct

    def tai_khoan(self, ten_dn: str) -> dict | None:
        return self.s.get(f"LOGIN#{str(ten_dn).strip().lower()}", "-")

    # ---------- mật khẩu: đổi, mã khôi phục, quên mật khẩu (không qua AI) ----------
    # Quên mật khẩu dùng MÃ KHÔI PHỤC hiện một lần lúc đăng ký (không email/SMS: không chờ, không tốn dịch vụ).
    # Đổi / khôi phục xong thì các phiên đăng nhập cũ hết hiệu lực (`mk_doi_luc` trong profile, handler kiểm).
    # Tài khoản thử nghiệm dùng chung cho giám khảo: KHÔNG cho đổi mật khẩu (một người đổi là cả nhóm bị khóa ngoài).

    SAI_TOI_DA, KHOA_GIAY = 5, 15 * 60

    def _login_cua(self, ct: str, ten_dn: str) -> tuple[str, dict]:
        ten_dn = str(ten_dn or "").strip().lower()
        rec = self.tai_khoan(ten_dn) if ten_dn else None
        if rec is None or rec.get("ct") != ct:
            raise LoiNghiepVu("Tên đăng nhập không đúng với tài khoản đang mở")
        if self.profile(ct).get("thu_nghiem"):
            raise LoiNghiepVu("Tài khoản thử nghiệm dùng chung nên không đổi được mật khẩu")
        return ten_dn, rec

    @staticmethod
    def _kiem_mat_khau_moi(moi: str) -> str:
        moi = str(moi or "")
        if len(moi) < 8:
            raise LoiNghiepVu("Mật khẩu mới phải có ít nhất 8 ký tự")
        return moi

    def _dat_mat_khau(self, ten_dn: str, rec: dict, moi: str) -> None:
        # +1 giây: token chỉ ghi lúc cấp theo giây; phiên cũ cấp CÙNG giây vẫn phải bị chặn (token mới cấp kèm cũng +1)
        luc = int(self.now().timestamp()) + 1
        self.s.put(f"LOGIN#{ten_dn}", "-", {**rec, "mk": auth.hash_mat_khau(moi), "sai": 0, "khoa_den": 0})
        prof = self.profile(rec["ct"])
        prof.update(mk_doi_luc=luc, ten_dang_nhap=ten_dn)
        self.luu_profile(rec["ct"], prof)

    def tao_ma_khoi_phuc(self, ten_dn: str) -> str:
        """Cấp mã khôi phục mới (mã cũ hết hiệu lực). Chỉ lưu bản băm."""
        ten_dn = str(ten_dn).strip().lower()
        rec = self.tai_khoan(ten_dn)
        if rec is None:
            raise LoiNghiepVu("Không có tài khoản này")
        ma = auth.tao_ma_khoi_phuc()
        self.s.put(f"LOGIN#{ten_dn}", "-", {**rec, "mkp": auth.hash_mat_khau(auth.chuan_hoa_ma(ma))})
        return ma

    def doi_mat_khau(self, ct: str, ten_dn: str, cu: str, moi: str) -> None:
        ten_dn, rec = self._login_cua(ct, ten_dn)
        if not auth.kiem_tra_mat_khau(str(cu or ""), rec["mk"]):
            raise LoiNghiepVu("Mật khẩu hiện tại không đúng")
        moi = self._kiem_mat_khau_moi(moi)
        if moi == str(cu):
            raise LoiNghiepVu("Mật khẩu mới phải khác mật khẩu hiện tại")
        self._dat_mat_khau(ten_dn, rec, moi)

    def cap_lai_ma_khoi_phuc(self, ct: str, ten_dn: str, mat_khau: str) -> str:
        ten_dn, rec = self._login_cua(ct, ten_dn)
        if not auth.kiem_tra_mat_khau(str(mat_khau or ""), rec["mk"]):
            raise LoiNghiepVu("Mật khẩu hiện tại không đúng")
        return self.tao_ma_khoi_phuc(ten_dn)

    def khoi_phuc_mat_khau(self, ten_dn: str, ma: str, moi: str) -> tuple[str, str]:
        """Quên mật khẩu: đúng mã khôi phục thì đặt mật khẩu mới, cấp mã mới. Sai 5 lần thì khóa 15 phút.
        Trả (ct, mã khôi phục mới)."""
        ten_dn = str(ten_dn or "").strip().lower()
        rec = self.tai_khoan(ten_dn) if ten_dn else None
        sai_chung = LoiNghiepVu("Tên đăng nhập hoặc mã khôi phục không đúng")
        if rec is None:
            raise sai_chung
        bay_gio = int(self.now().timestamp())
        if int(rec.get("khoa_den") or 0) > bay_gio:
            phut = (int(rec["khoa_den"]) - bay_gio + 59) // 60
            raise LoiNghiepVu(f"Nhập sai quá nhiều lần. Thử lại sau {phut} phút.")
        if self.profile(rec["ct"]).get("thu_nghiem"):
            raise LoiNghiepVu("Tài khoản thử nghiệm dùng chung nên không đặt lại mật khẩu được")
        if not rec.get("mkp"):
            raise LoiNghiepVu("Tài khoản này chưa tạo mã khôi phục. Liên hệ đội Trọ Nhàn để đặt lại mật khẩu.")
        if not auth.kiem_tra_mat_khau(auth.chuan_hoa_ma(ma), rec["mkp"]):
            sai = int(rec.get("sai") or 0) + 1
            khoa = bay_gio + self.KHOA_GIAY if sai >= self.SAI_TOI_DA else 0
            self.s.put(f"LOGIN#{ten_dn}", "-", {**rec, "sai": 0 if khoa else sai, "khoa_den": khoa})
            raise sai_chung
        moi = self._kiem_mat_khau_moi(moi)
        self._dat_mat_khau(ten_dn, rec, moi)
        return rec["ct"], self.tao_ma_khoi_phuc(ten_dn)

    # ---------- tài khoản ngân hàng nhận tiền (VietQR + SePay) ----------

    def _kiem_tra_ngan_hang(self, ct: str, bin_: str, ten_ngan_hang: str, so_tk: str, ten_tk: str) -> dict:
        prof = self.profile(ct)
        if prof.get("thu_nghiem") or prof.get("demo"):
            raise LoiNghiepVu("Tài khoản thử nghiệm dùng tài khoản ngân hàng giả")
        nh = {"bin": str(bin_), "ten_ngan_hang": str(ten_ngan_hang)[:40],
              "so_tk": re.sub(r"[\s.-]", "", str(so_tk)), "ten_tk": bo_dau(str(ten_tk)).upper().strip()[:60]}
        if not re.fullmatch(r"\d{4,20}", nh["so_tk"]) or not nh["bin"].isdigit():
            raise LoiNghiepVu("Số tài khoản hoặc mã ngân hàng không hợp lệ")
        if not nh["ten_tk"]:
            raise LoiNghiepVu("Thiếu tên chủ tài khoản")
        return nh

    def cai_ngan_hang(self, ct: str, bin_: str, ten_ngan_hang: str, so_tk: str, ten_tk: str) -> dict:
        nh = self._kiem_tra_ngan_hang(ct, bin_, ten_ngan_hang, so_tk, ten_tk)
        prof = self.profile(ct)
        cu = (prof.get("ngan_hang") or {}).get("so_tk")
        if cu and cu != nh["so_tk"] and (self.s.get(f"ACCT#{cu}", "-") or {}).get("ct") == ct:
            self.s.delete(f"ACCT#{cu}", "-")
        prof["ngan_hang"] = nh
        self.luu_profile(ct, prof)
        self.s.put(f"ACCT#{nh['so_tk']}", "-", {"ct": ct})
        return nh

    # ---------- hợp đồng thuê phòng (in ra ký tay) ----------
    # Thông tin chủ trọ (CCCD...) do CHỦ TRỌ tự điền ở Cài đặt, in lên hợp đồng; KHÔNG bao giờ đưa cho AI.
    # Người thuê tự ghi CCCD / ngày sinh / địa chỉ lên bản in. AI chỉ điền ngày bắt đầu, thời hạn, tiền cọc, ngày thu tiền;
    # mọi con số khác (giá, phí) code lấy từ sổ trọ. Điều khoản là mẫu cố định ở giao diện, AI không viết điều khoản.

    TRUONG_CHU_TRO = ("ho_ten", "ngay_sinh", "cccd", "ngay_cap", "noi_cap", "dia_chi", "sdt", "dia_chi_nha_tro")

    def cai_chu_tro(self, ct: str, tt: dict) -> dict:
        ra = {k: re.sub(r"\s+", " ", str(tt.get(k) or "")).strip()[:160] for k in self.TRUONG_CHU_TRO}
        if ra["cccd"] and not re.fullmatch(r"\d{9}|\d{12}", ra["cccd"]):
            raise LoiNghiepVu("Số CCCD phải có 12 chữ số (hoặc CMND 9 chữ số)")
        prof = self.profile(ct)
        prof["chu_tro"] = ra
        self.luu_profile(ct, prof)
        return ra

    def de_xuat_hop_dong(self, ct: str, ma, ngay_bat_dau: str, thoi_han_thang: int, tien_coc: int,
                         ngay_thu_tien: int = 5) -> dict:
        r = self.phong(ct, ma)
        # Bản nháp trả phòng / đổi người thuê của phòng này còn chờ duyệt: hợp đồng không được lấy tên người CŨ
        # (noi_tiep sẽ áp bản nháp đó lên bản sao rồi soạn lại; trả phòng xong thì phòng trống → hỏi người thuê mới)
        if any(d["loai"] == "cap_nhat_phong" and (d.get("payload") or {}).get("ma") == r["ma"]
               and ((d.get("payload") or {}).get("tra_phong") or "ten_nguoi_thue" in (d.get("payload") or {}))
               for d in self.nhaps(ct)):
            raise LoiNghiepVu(f"{r['ma']} có bản nháp đổi người thuê đang chờ duyệt")
        if not r.get("ten_nguoi_thue"):
            raise LoiNghiepVu(f"{r['ma']} chưa có người thuê. Hỏi chủ trọ tên người thuê (và SĐT, số người nếu có). Khi có tên, "
                              "trong CÙNG một lượt gọi cap_nhat_phong (thêm người thuê) RỒI gọi lại soan_hop_dong với đúng "
                              "ngày bắt đầu, thời hạn, tiền cọc chủ trọ đã nói: hệ thống tự nối hai bản nháp")
        try:
            bd = datetime.strptime(str(ngay_bat_dau), "%Y-%m-%d").date()
        except ValueError:
            raise LoiNghiepVu("Ngày bắt đầu phải có dạng YYYY-MM-DD") from None
        thoi_han_thang, tien_coc, ngay_thu_tien = int(thoi_han_thang), int(tien_coc), int(ngay_thu_tien)
        if not 1 <= thoi_han_thang <= 60:
            raise LoiNghiepVu("Thời hạn hợp đồng từ 1 đến 60 tháng")
        if not 0 <= tien_coc <= 200_000_000:
            raise LoiNghiepVu("Tiền cọc không hợp lệ")
        if not 1 <= ngay_thu_tien <= 28:
            raise LoiNghiepVu("Ngày thu tiền hằng tháng từ 1 đến 28")
        # ngày kết thúc = cùng ngày sau N tháng, lùi 1 ngày (vd 01/12/2026 + 12 tháng → 30/11/2027)
        m = bd.month - 1 + thoi_han_thang
        nam, thang = bd.year + m // 12, m % 12 + 1
        import calendar
        kt = bd.replace(year=nam, month=thang, day=min(bd.day, calendar.monthrange(nam, thang)[1]))
        from datetime import timedelta
        kt = kt - timedelta(days=1)
        bg = self.profile(ct).get("bang_gia") or {}
        p = {
            "ma": r["ma"], "ten_nguoi_thue": r["ten_nguoi_thue"], "sdt_nguoi_thue": r.get("sdt"), "so_nguoi": r.get("so_nguoi"),
            "ngay_bat_dau": bd.isoformat(), "ngay_ket_thuc": kt.isoformat(), "thoi_han_thang": thoi_han_thang,
            "tien_coc": tien_coc, "ngay_thu_tien": ngay_thu_tien,
            "gia_phong": int(r.get("gia_phong") or bg.get("gia_phong") or 0),
            "bang_gia": bg, "so_luong_phi": r.get("so_luong_phi") or {},
        }
        cb = []
        if not (self.profile(ct).get("chu_tro") or {}).get("ho_ten"):
            cb.append({"ma": "THIEU_CHU_TRO", "muc": "canh_bao", "thong_diep":
                       "Chưa có thông tin chủ trọ (Cài đặt → Thông tin chủ trọ). Phần Bên cho thuê sẽ để trống để ghi tay."})
        return self.tao_nhap(
            ct, "hop_dong", p,
            f"Hợp đồng thuê {r['ma']} với {r['ten_nguoi_thue']}: từ {bd:%d/%m/%Y} đến {kt:%d/%m/%Y} ({thoi_han_thang} tháng), "
            f"tiền phòng {vnd(p['gia_phong'])}/tháng, cọc {vnd(tien_coc)}, thu tiền trước ngày {ngay_thu_tien} hằng tháng",
            cb,
        )

    def _ap_hop_dong(self, ct: str, p: dict) -> str:
        hd = {**p, "id": p.get("nhap_id") or _id(), "tao_luc": self.now().isoformat(), "nha_tro": self.profile(ct).get("ten"),
              "chu_tro": self.profile(ct).get("chu_tro") or {}}
        self.s.put(_pk(ct), f"HOPDONG#{hd['id']}", hd)
        return f"Đã lập hợp đồng thuê {p['ma']}. Mở trang phòng {p['ma']} để xem và in"

    def hop_dongs(self, ct: str) -> list[dict]:
        return sorted(self.s.query(_pk(ct), "HOPDONG#"), key=lambda h: h["tao_luc"], reverse=True)

    def xoa_hop_dong(self, ct: str, id_: str) -> None:
        if not re.fullmatch(r"[a-f0-9]{6,40}", id_ or ""):
            raise LoiNghiepVu("Mã hợp đồng không hợp lệ")
        self.s.delete(_pk(ct), f"HOPDONG#{id_}")

    def de_xuat_ngan_hang(self, ct: str, ngan_hang: str, so_tk: str, ten_tk: str) -> dict:
        tim = tim_ngan_hang(ngan_hang)
        if tim is None:
            raise LoiNghiepVu(f"Chưa hỗ trợ ngân hàng '{ngan_hang}'. Nhờ chủ trọ nói rõ tên ngân hàng "
                              "(vd Vietcombank, MB Bank, Techcombank) hoặc cài trong tab Tiền về.")
        nh = self._kiem_tra_ngan_hang(ct, tim[0], tim[1], so_tk, ten_tk)
        return self.tao_nhap(ct, "ngan_hang", nh,
                             f"Tài khoản nhận tiền: {nh['ten_ngan_hang']} {nh['so_tk']} — {nh['ten_tk']}")

    def _ap_ngan_hang(self, ct: str, p: dict) -> str:
        nh = self.cai_ngan_hang(ct, p["bin"], p["ten_ngan_hang"], p["so_tk"], p["ten_tk"])
        return f"Đã cài tài khoản nhận tiền {nh['ten_ngan_hang']} {nh['so_tk']}"

    def bang_gia(self, ct: str) -> BangGia | None:
        d = self.profile(ct).get("bang_gia")
        return bang_gia_tu_dict(d) if d else None

    def phongs(self, ct: str) -> list[dict]:
        return sorted(self.s.query(_pk(ct), "PHONG#"), key=lambda r: int(r["ma"][1:]))

    def phong(self, ct: str, ma) -> dict:
        ma = chuan_hoa_ma_phong(ma)
        r = self.s.get(_pk(ct), f"PHONG#{ma}")
        if r is None:
            raise LoiNghiepVu(f"Không có phòng {ma}")
        return r

    def luu_phong(self, ct: str, r: dict) -> None:
        self.s.put(_pk(ct), f"PHONG#{r['ma']}", r)

    # ---------- chỉ số ----------

    @contextmanager
    def phien(self):
        """
        Trong một yêu cầu (một lần mở trang / một tin chat): đọc TẤT CẢ chỉ số của nhà trọ bằng 1 query rồi dùng lại.
        Không có phiên thì mỗi phòng dò ngược tới 24 kỳ = hàng trăm lượt đọc DynamoDB mỗi lần tải trang.
        Cache theo luồng, xóa khi ghi chỉ số và khi hết phiên (Lambda/AgentCore khác tiến trình không dùng chung).
        """
        cu = getattr(self._tl, "cache", None)
        if cu is None:
            self._tl.cache = {}
        try:
            yield
        finally:
            if cu is None:
                self._tl.cache = None

    def _bang_chi_so(self, ct: str) -> dict[str, int] | None:
        cache = getattr(self._tl, "cache", None)
        if cache is None:
            return None
        if ct not in cache:
            cache[ct] = {f"{r['ky']}#{r['ma']}#{r['loai']}": int(r["gia_tri"]) for r in self.s.query(_pk(ct), "CHISO#")}
        return cache[ct]

    def _xoa_cache(self, ct: str) -> None:
        cache = getattr(self._tl, "cache", None)
        if cache is not None:
            cache.pop(ct, None)

    def chi_so(self, ct: str, ky: str, ma: str, loai: str) -> int | None:
        bang = self._bang_chi_so(ct)
        if bang is not None:
            return bang.get(f"{ky}#{ma}#{loai}")
        r = self.s.get(_pk(ct), f"CHISO#{ky}#{ma}#{loai}")
        return None if r is None else int(r["gia_tri"])

    def moc_truoc(self, ct: str, ky: str, ma: str, loai: str) -> int | None:
        """Chỉ số đã duyệt gần nhất trước kỳ `ky` (tối đa 24 kỳ), nếu không có thì chỉ số đầu của phòng.
        None = phòng mới chưa được nhập chỉ số đầu (chưa có mốc để tính tiêu thụ)."""
        k = ky
        for _ in range(24):
            k = K.ky_truoc(k)
            v = self.chi_so(ct, k, ma, loai)
            if v is not None:
                return v
        v = (self.phong(ct, ma).get("chi_so_dau") or {}).get(loai, 0)
        return None if v is None else int(v)

    def chi_so_truoc(self, ct: str, ky: str, ma: str, loai: str) -> int:
        v = self.moc_truoc(ct, ky, ma, loai)
        return 0 if v is None else v

    def lich_su_tieu_thu(self, ct: str, ky: str, ma: str, loai: str, n: int = 3) -> list[int]:
        out, k = [], ky
        for _ in range(n):
            k = K.ky_truoc(k)
            moi = self.chi_so(ct, k, ma, loai)
            if moi is None:
                break
            out.append(moi - self.chi_so_truoc(ct, k, ma, loai))
        return out

    def kiem_tra_voi_ky_truoc(self, ct: str, ky: str, ma: str, loai: str, gia_tri: int) -> tuple[int, list[billing.CanhBao]]:
        """(chỉ số kỳ trước, cảnh báo) cho một số định ghi vào kỳ `ky`."""
        cu = self.chi_so_truoc(ct, ky, ma, loai)
        return cu, billing.kiem_tra_chi_so(cu, gia_tri, self.lich_su_tieu_thu(ct, ky, ma, loai))

    def loc_chi_so_hop_ly(self, ct: str, ma: str, loai: str, ds: list[int]) -> list[int]:
        """Bỏ các số vô lý so với kỳ trước (vd 111718 khi kỳ trước 11630) trước khi gợi ý cho chủ trọ."""
        ky = self.ky_hien_tai()
        return [g for g in ds
                if not any(c.ma in VO_LY for c in self.kiem_tra_voi_ky_truoc(ct, ky, ma, loai, g)[1])]

    # ---------- bản nháp ----------

    def tao_nhap(self, ct: str, loai: str, payload: dict, mo_ta: str, canh_bao: list[dict] | None = None) -> dict:
        d = {
            "id": _id(),
            "loai": loai,
            "payload": payload,
            "mo_ta": mo_ta,
            "canh_bao": canh_bao or [],
            "tao_luc": self.now().isoformat(),
        }
        self.s.put(_pk(ct), f"NHAP#{d['id']}", d)
        return d

    def nhaps(self, ct: str) -> list[dict]:
        return sorted(self.s.query(_pk(ct), "NHAP#"), key=lambda d: d["tao_luc"])

    def huy_nhap(self, ct: str, nhap_id: str) -> None:
        """Chủ trọ bấm Bỏ: xóa bản nháp, và mọi bản nháp NỐI TIẾP cần nó (không còn gì để dựa vào)."""
        d = self.s.get(_pk(ct), f"NHAP#{nhap_id}")
        self.s.delete(_pk(ct), f"NHAP#{nhap_id}")
        if d and d.get("loai") == "bien_lai":
            self._bo_cho_xac_nhan(ct, d["payload"]["ma_hd"], nhap_id)
        for n in self.nhaps(ct):
            if nhap_id in (n.get("phu_thuoc") or []):
                self.huy_nhap(ct, n["id"])

    def duyet_nhap(self, ct: str, nhap_id: str) -> dict:
        d = self.s.get(_pk(ct), f"NHAP#{nhap_id}")
        if d is None:
            if self.s.get(_pk(ct), f"DUYET#{nhap_id}") is not None:  # đã được duyệt kèm một bản nối tiếp
                return {"ok": True, "ket_qua": "Đã duyệt cùng bản nháp khác", "da_duyet_truoc": True}
            raise LoiNghiepVu("Bản nháp không còn tồn tại")
        fn = {
            "tao_nha_tro": self._ap_tao_nha_tro,
            "ghi_chi_so": self._ap_ghi_chi_so,
            "cap_nhat_phong": self._ap_cap_nhat_phong,
            "dieu_chinh": self._ap_dieu_chinh,
            "lap_hoa_don": self._ap_lap_hoa_don,
            "bang_gia": self._ap_bang_gia,
            "ngan_hang": self._ap_ngan_hang,
            "thu_tien": self._ap_thu_tien,
            "hoa_don_rieng": self._ap_hoa_don_rieng,
            "huy_thu": self._ap_huy_thu,
            "bien_lai": self._ap_bien_lai,
            "hop_dong": self._ap_hop_dong,
        }.get(d["loai"])
        if fn is None:
            raise LoiNghiepVu("Loại bản nháp này không còn dùng nữa, anh/chị bấm Hủy để xóa nó")
        # Bản nối tiếp: duyệt TRƯỚC các bản nháp nó cần (đúng thứ tự), chủ trọ chỉ bấm một lần
        kem = []
        for dep in d.get("phu_thuoc") or []:
            if self.s.get(_pk(ct), f"NHAP#{dep}") is not None:
                kem.append(self.duyet_nhap(ct, dep)["ket_qua"])
        # Khóa: hai yêu cầu duyệt cùng lúc (bấm 2 lần, 2 máy) không được áp dụng 2 lần (vd khoản trừ bị trừ đôi)
        khoa = f"DUYET#{nhap_id}"
        if not self.s.put_if_absent(_pk(ct), khoa, {"luc": self.now().isoformat()}):
            raise LoiNghiepVu("Bản nháp này đang được duyệt hoặc đã duyệt xong")
        payload = d["payload"]
        try:
            if d.get("lam_lai"):
                # Bản nối tiếp được soạn trên BẢN SAO (mã hóa đơn, số tiền ở đó là giả định): soạn lại trên dữ liệu thật
                # bây giờ khi các bản cần đã duyệt, và áp dụng kết quả mới (mọi kiểm tra chạy lại).
                self.s.delete(_pk(ct), f"NHAP#{nhap_id}")
                try:
                    ll = d["lam_lai"]
                    moi = getattr(self, ll["fn"])(ct, *ll["args"], **ll["kw"])
                except Exception:
                    self.s.put(_pk(ct), f"NHAP#{nhap_id}", d)
                    raise
                self.s.delete(_pk(ct), f"NHAP#{moi['id']}")
                payload = moi["payload"]
            if d["loai"] == "hop_dong":  # hợp đồng lấy mã của bản nháp: khung chat bấm vào trước hay sau khi duyệt đều mở đúng
                payload = {**payload, "nhap_id": nhap_id}
            ket_qua = fn(ct, payload)
            self.s.delete(_pk(ct), f"NHAP#{nhap_id}")  # duyệt xong: KHÔNG dùng huy_nhap (sẽ bỏ luôn các bản nối tiếp)
        except Exception:
            self.s.delete(_pk(ct), khoa)  # áp dụng hỏng → cho duyệt lại sau khi sửa
            raise
        if kem:
            ket_qua = "; ".join([*kem, str(ket_qua)])
        kq: dict = {"ok": True, "ket_qua": ket_qua}
        if d["loai"] == "lap_hoa_don":  # giao diện hiện mã VietQR của các hóa đơn vừa lập ngay sau khi duyệt
            ky = payload["ky"]
            hds = [self.hoa_don(ct, ky, x["ma"]) for x in payload.get("xem_truoc") or []]
            kq["hoa_don"] = [h["ma_hd"] for h in hds if h]
        if d["loai"] == "hoa_don_rieng":
            ma_hd = str(ket_qua).split("hóa đơn riêng ", 1)[-1].split(" ", 1)[0]
            kq["hoa_don"] = [ma_hd] if ma_hd.startswith("TR") else []
        return kq

    # ---------- đề xuất (tạo nháp, có kiểm tra) ----------

    def _ky_ghi(self, ky: str | None) -> str:
        """Kỳ để ghi dữ liệu: trống = kỳ hiện tại; phải đúng dạng YYYY-MM và không ở tương lai
        (mô hình hay tự điền kỳ, có lúc sai năm/sai dạng)."""
        hien_tai = self.ky_hien_tai()
        ky = str(ky).strip() if ky else hien_tai
        if not K.hop_le(ky):
            raise LoiNghiepVu(f"Kỳ '{ky}' không hợp lệ (cần dạng YYYY-MM). Bỏ trống để dùng kỳ hiện tại {hien_tai}.")
        if ky > max(hien_tai, self.thang_lich()):  # đầu tháng 12: kỳ đang thu là 11, chủ trọ vẫn ghi được cho tháng 12
            raise LoiNghiepVu(f"Kỳ {ky} chưa tới (kỳ đang thu {hien_tai}). Bỏ trống để dùng kỳ đang thu.")
        return ky

    def _id_chi_so_dau_dang_cho(self, ct: str, ma: str, loai: str) -> str | None:
        i = None
        for n in self.nhaps(ct):
            pl = n.get("payload") or {}
            if n["loai"] == "cap_nhat_phong" and pl.get("ma") == ma and (pl.get("chi_so_dau") or {}).get(loai) is not None:
                i = n["id"]
        return i

    # ---------- bản nháp nối tiếp ----------
    # Chủ trọ nhắn nhiều việc nối nhau trong một câu ("điện P1 là 1290, lập hóa đơn luôn"; "tạo nhà 3 phòng, P1 có An";
    # "P2 trả đủ rồi, cho trả phòng"...). Việc sau cần việc trước được DUYỆT, nên trước đây bị chặn, chủ trọ phải duyệt rồi
    # nhắn lại. Giờ: thử trên BẢN SAO dữ liệu của nhà trọ, coi như các bản nháp đang chờ đã duyệt; nếu làm được thì tạo
    # bản nháp nối tiếp (phu_thuoc = các bản thật sự cần). Duyệt nó = duyệt luôn các bản cần, rồi SOẠN LẠI trên dữ liệu thật.

    NOI_TIEP = {"de_xuat_lap_hoa_don", "de_xuat_cap_nhat_phong", "de_xuat_thu_tien", "de_xuat_hop_dong",
                "de_xuat_hoa_don_rieng", "de_xuat_dieu_chinh", "de_xuat_huy_thu", "de_xuat_chi_so", "de_xuat_sua_bang_gia"}
    _KHONG_SAO = ("PHIEN#", "DAUVET", "CHAT", "THU#")  # lịch sử chat, dấu vết, sổ thu: không cần để thử

    def _ban_sao(self, ct: str):
        from .store import MemoryStore

        m = MemoryStore()
        for sk, v in self.s.items(_pk(ct)):
            if sk.startswith(self._KHONG_SAO):
                continue
            m.put(_pk(ct), sk, v)
            if sk.startswith("HD#"):  # tham chiếu mã hóa đơn / link nằm ngoài khóa nhà trọ: dựng lại trong bản sao
                ref = {"ct": ct, "ky": v["ky"], "ma": v["phong"], **({"sk": v["sk"]} if v.get("sk") else {})}
                m.put(f"MAHD#{v['ma_hd']}", "-", ref)
                m.put(f"TOKEN#{v['token']}", "-", ref)
        return m

    def noi_tiep(self, ct: str, fn: str, *args, **kw) -> dict:
        """Gọi de_xuat_*; nếu bị chặn vì việc khác còn chờ duyệt thì tạo bản nháp nối tiếp (xem chú thích ở trên)."""
        if fn not in self.NOI_TIEP:
            raise ValueError(fn)
        try:
            return getattr(self, fn)(ct, *args, **kw)
        except LoiNghiepVu as loi_goc:
            cho = [n["id"] for n in self.nhaps(ct)]
            if not cho:
                raise
            goc = self._ban_sao(ct)
            loi_sau: list[LoiNghiepVu] = []

            def thu(ids: list[str]) -> dict | None:
                s = Service(goc.sao(), now=self.now)
                for i in ids:
                    if s.s.get(_pk(ct), f"NHAP#{i}") is None:  # đã duyệt kèm bản trước
                        continue
                    try:
                        s.duyet_nhap(ct, i)
                    except LoiNghiepVu:
                        return None
                try:
                    return getattr(s, fn)(ct, *args, **kw)
                except LoiNghiepVu as e:
                    loi_sau.append(e)
                    return None

            if thu(cho) is None:
                # hợp đồng: duyệt hết bản chờ rồi vẫn không được thì báo lỗi của trạng thái SAU khi duyệt (trả phòng chờ
                # duyệt → "chưa có người thuê") để trợ lý hỏi tên người thuê mới
                raise (loi_sau[-1] if loi_sau and fn == "de_xuat_hop_dong" else loi_goc) from None
            can = list(cho)
            for i in reversed(cho):  # chỉ giữ những bản thật sự cần
                bot = [x for x in can if x != i]
                if thu(bot) is not None:
                    can = bot
            d = thu(can)
            ten = [n["mo_ta"] for n in self.nhaps(ct) if n["id"] in can]
            d = {**d, "phu_thuoc": can, "lam_lai": {"fn": fn, "args": list(args), "kw": kw},
                 "mo_ta": f"{d['mo_ta']}. Duyệt bản này sẽ duyệt luôn: " + "; ".join(ten)}
            self.s.put(_pk(ct), f"NHAP#{d['id']}", d)
            return d

    def _chi_so_dau_dang_cho(self, ct: str, ma: str, loai: str) -> int | None:
        """Chỉ số đầu nằm trong bản nháp cập nhật phòng CHƯA duyệt (bản mới nhất)."""
        v = None
        for n in self.nhaps(ct):
            pl = n.get("payload") or {}
            if n["loai"] == "cap_nhat_phong" and pl.get("ma") == ma and (pl.get("chi_so_dau") or {}).get(loai) is not None:
                v = int(pl["chi_so_dau"][loai])
        return v

    def de_xuat_tao_nha_tro(self, ct: str, p: dict) -> dict:
        so_phong = int(p["so_phong"])
        if not 1 <= so_phong <= 50:
            raise LoiNghiepVu("Số phòng phải từ 1 đến 50")
        bg = {
            "gia_phong": int(p["gia_phong"]),
            "don_gia_dien": int(p["don_gia_dien"]),
            "cach_tinh_nuoc": p["cach_tinh_nuoc"],
            "don_gia_nuoc": int(p["don_gia_nuoc"]),
            "phi_co_dinh": [chuan_hoa_phi(f) for f in p.get("phi_co_dinh") or []],
            "lam_tron_boi_so": int(p.get("lam_tron_boi_so") or 1),
            "kieu_lam_tron": p.get("kieu_lam_tron") or "gan_nhat",
        }
        bang_gia_tu_dict(bg)  # kiểm tra hợp lệ
        phi = ", ".join(mo_ta_phi(f) for f in bg["phi_co_dinh"])
        nuoc = "khối" if bg["cach_tinh_nuoc"] == "theo_khoi" else "người"
        mo_ta = (
            f"Tạo {so_phong} phòng, giá {vnd(bg['gia_phong'])}/tháng, điện {vnd(bg['don_gia_dien'])}/số, "
            f"nước {vnd(bg['don_gia_nuoc'])}/{nuoc}" + (f", {phi}" if phi else "")
        )
        return self.tao_nhap(ct, "tao_nha_tro", {"so_phong": so_phong, "bang_gia": bg}, mo_ta)

    def _phi_theo_so_luong(self, ct: str, ten) -> dict:
        """Tìm khoản phí theo số lượng trong bảng giá theo tên chủ trọ nói (không phân biệt hoa thường / dấu / cách)."""
        # Bảng giá đang dùng + bảng giá trong bản nháp CHƯA duyệt (mới nhất): chủ trọ vừa đổi phí sang tính theo số xe
        # và khai số xe trong CÙNG một lượt thì vẫn tạo được cả hai bản nháp (duyệt bảng giá trước).
        bg = self.profile(ct).get("bang_gia") or {}
        for n in self.nhaps(ct):
            if n["loai"] == "bang_gia":
                bg = n["payload"]["bang_gia"]
        tat_ca = list(map(chuan_hoa_phi, bg.get("phi_co_dinh") or []))
        khop = _khop_ten_phi(ten, tat_ca)
        if len(khop) > 1:
            raise LoiNghiepVu(f"'{ten}' khớp nhiều khoản phí ({', '.join(f['ten'] for f in khop)}). Hỏi chủ trọ là khoản nào.")
        if khop and khop[0]["tinh_theo"] == "so_luong":
            return khop[0]
        if khop:
            # Lỗi thật 30/11: phí "Tiền xe máy" tạo từ trước đang tính CỐ ĐỊNH theo phòng, mô hình cứ khai số xe
            f = khop[0]
            theo = "mỗi phòng (cố định)" if f["tinh_theo"] == "phong" else "theo số người"
            raise PhiChuaTheoSoLuong(
                f"Phí '{f['ten']}' hiện tính {theo} ({mo_ta_phi(f)}), KHÔNG theo số lượng nên chưa khai số được. Nếu chủ trọ "
                f"muốn tính theo số xe/chiếc thì gọi sua_bang_gia đổi khoản '{f['ten']}' sang đơn vị 'chiếc' RỒI gọi lại "
                "cap_nhat_phong (cả hai trong lượt này), báo chủ trọ duyệt bảng giá trước.", f)
        co = ", ".join(f"{f['ten']} ({f['don_vi']})" for f in tat_ca if f["tinh_theo"] == "so_luong")
        raise LoiNghiepVu(f"Bảng giá chưa có khoản phí nào khớp '{ten}'"
                          + (f" (phí theo số lượng đang có: {co})." if co else ". Thêm phí bằng sua_bang_gia trước, vd Gửi xe 100.000đ/chiếc."))

    def chi_so_cho_duyet(self, ct: str, ky: str, ma: str, loai: str) -> int | None:
        """Chỉ số kỳ `ky` đang nằm trong bản nháp CHƯA duyệt (bản mới nhất), nếu có."""
        v = None
        for n in self.nhaps(ct):
            pl = n.get("payload") or {}
            if n["loai"] == "ghi_chi_so" and (pl.get("ma"), pl.get("loai"), pl.get("ky")) == (ma, loai, ky):
                v = int(pl["gia_tri"])
        return v

    def ly_do_day_du(self, ct: str, ky: str, ma: str, ly_do: str) -> str:
        """'chưa có chỉ số điện' mà số đó đang chờ duyệt → nói rõ là cần DUYỆT (lỗi thật benchmark 30/11: mô hình bảo
        'chưa có chỉ số' trong khi chủ trọ vừa gửi số, chỉ chưa bấm Duyệt)."""
        if not ly_do.startswith("chưa có chỉ số "):
            return ly_do
        cho, chua = [], []
        for loai, ten in TEN_LOAI.items():
            if ten in ly_do.removeprefix("chưa có chỉ số ").split(" và "):
                v = self.chi_so_cho_duyet(ct, ky, ma, loai)
                (cho if v is not None else chua).append(f"{ten} {v}" if v is not None else ten)
        phan = []
        if cho:
            phan.append(f"chỉ số {' và '.join(cho)} đang chờ chủ trọ duyệt (vào Chờ duyệt bấm Duyệt)")
        if chua:
            phan.append(f"chưa có chỉ số {' và '.join(chua)} kỳ này")
        return "; ".join(phan) or ly_do

    def thieu_so_luong_phi(self, ct: str, r: dict) -> list[str]:
        """Các phí theo số lượng mà phòng chưa khai (đang tính 0) — để nhắc chủ trọ."""
        bg = self.profile(ct).get("bang_gia") or {}
        da = r.get("so_luong_phi") or {}
        return [f["ten"] for f in map(chuan_hoa_phi, bg.get("phi_co_dinh") or [])
                if f["tinh_theo"] == "so_luong" and f["ten"] not in da]

    def de_xuat_sua_bang_gia(self, ct: str, p: dict) -> dict:
        """Sửa một phần bảng giá: ô nào có giá trị thì đổi; `phi` thêm hoặc sửa khoản phí theo tên; `bo_phi` bỏ khoản phí."""
        cu = self.profile(ct).get("bang_gia")
        if not cu:
            raise LoiNghiepVu("Nhà trọ chưa thiết lập bảng giá, dùng tao_nha_tro trước")
        moi = {**cu, "phi_co_dinh": [chuan_hoa_phi(f) for f in cu.get("phi_co_dinh") or []]}
        phan = []
        for k, ten in (("gia_phong", "giá phòng"), ("don_gia_dien", "giá điện"), ("don_gia_nuoc", "giá nước"),
                       ("lam_tron_boi_so", "làm tròn")):
            if p.get(k) is not None and int(p[k]) != int(moi.get(k) or 0):
                phan.append(f"{ten} {vnd(int(moi.get(k) or 0))} → {vnd(int(p[k]))}")
                moi[k] = int(p[k])
        if p.get("cach_tinh_nuoc") and p["cach_tinh_nuoc"] != moi["cach_tinh_nuoc"]:
            moi["cach_tinh_nuoc"] = p["cach_tinh_nuoc"]
            phan.append("nước tính " + ("theo khối (đồng hồ)" if p["cach_tinh_nuoc"] == "theo_khoi" else "theo người"))
        for x in p.get("bo_phi") or []:
            khop = _khop_ten_phi(x, moi["phi_co_dinh"])
            if len(khop) != 1:
                raise LoiNghiepVu(f"Không rõ khoản phí cần bỏ '{x}'" + (
                    f" (khớp nhiều khoản: {', '.join(f['ten'] for f in khop)})" if khop else " (không có trong bảng giá)"))
            moi["phi_co_dinh"] = [f for f in moi["phi_co_dinh"] if f is not khop[0]]
            phan.append(f"bỏ phí {khop[0]['ten']}")
        for f in p.get("phi") or []:
            f = chuan_hoa_phi(f)
            # Trùng khoản đã có (kể cả gọi tắt: "xe máy" = "Tiền xe máy") → SỬA khoản đó, không thêm khoản thứ hai
            # (lỗi thật 30/11: sẽ tính tiền xe hai lần)
            khop = _khop_ten_phi(f["ten"], moi["phi_co_dinh"])
            if len(khop) > 1:
                raise LoiNghiepVu(f"'{f['ten']}' khớp nhiều khoản phí ({', '.join(g['ten'] for g in khop)}). Hỏi chủ trọ sửa khoản nào.")
            i = next((i for i, g in enumerate(moi["phi_co_dinh"]) if khop and g is khop[0]), None)
            if i is None:
                moi["phi_co_dinh"].append(f)
                phan.append(f"thêm phí {mo_ta_phi(f)}")
            else:
                moi["phi_co_dinh"][i] = {**f, "ten": moi["phi_co_dinh"][i]["ten"]}  # giữ tên cũ: số lượng đã khai vẫn khớp
                phan.append(f"phí {mo_ta_phi(moi['phi_co_dinh'][i])}")
        if not phan:
            raise LoiNghiepVu("Bảng giá không có gì thay đổi")
        bang_gia_tu_dict(moi)  # kiểm tra hợp lệ
        canh_bao = []
        if any(f["tinh_theo"] == "so_luong" for f in moi["phi_co_dinh"]):
            canh_bao.append({"ma": "KHAI_SO_LUONG", "muc": "canh_bao", "thong_diep":
                             "Phí theo số lượng: khai số lượng cho từng phòng (vd phòng 2 có 2 xe); phòng chưa khai tính 0."})
        return self.tao_nhap(ct, "bang_gia", {"bang_gia": moi}, "Sửa bảng giá: " + "; ".join(phan), canh_bao)

    def _ap_bang_gia(self, ct: str, p: dict) -> str:
        prof = self.profile(ct)
        prof["bang_gia"] = p["bang_gia"]
        self.luu_profile(ct, prof)
        ky = self.ky_hien_tai()
        bao = "".join(self._tinh_lai_bao(ct, ky, r["ma"]) for r in self.phongs(ct) if self.hoa_don(ct, ky, r["ma"]))
        return "Đã lưu bảng giá mới" + bao

    def de_xuat_chi_so(
        self, ct: str, ma, loai: str, gia_tri: int, ky: str | None = None,
        anh_key: str | None = None, do_tin_cay: float | None = None, anh_cat_key: str | None = None,
    ) -> dict:
        ky = self._ky_ghi(ky)
        r = self.phong(ct, ma)
        if loai not in LOAI_CHI_SO:
            raise LoiNghiepVu("Loại chỉ số phải là 'dien' hoặc 'nuoc'")
        gia_tri = int(gia_tri)
        if gia_tri < 0:
            raise LoiNghiepVu("Chỉ số không được âm")
        # Không tạo nháp trùng (lỗi thật benchmark 30/11: xin hóa đơn → mô hình ghi lại số đã duyệt)
        ten_l = TEN_LOAI[loai]
        if self.chi_so(ct, ky, r["ma"], loai) == gia_tri:
            raise LoiNghiepVu(f"Chỉ số {ten_l} {r['ma']} {K.ten_ky(ky)} đã được ghi là {gia_tri} rồi, KHÔNG cần ghi lại.")
        for n in self.nhaps(ct):
            pl = n.get("payload") or {}
            if n["loai"] == "ghi_chi_so" and (pl.get("ma"), pl.get("loai"), pl.get("ky")) == (r["ma"], loai, ky):
                if pl.get("gia_tri") == gia_tri:
                    raise LoiNghiepVu(f"Chỉ số {ten_l} {r['ma']} = {gia_tri} đang có bản nháp chờ duyệt, KHÔNG tạo thêm. "
                                      "Nhắc chủ trọ vào Chờ duyệt bấm Duyệt.")
                # Số khác cho cùng ô: số mới thay bản nháp cũ (tránh duyệt cả hai, số nào duyệt sau thắng)
                self.huy_nhap(ct, n["id"])
        cu = self.moc_truoc(ct, ky, r["ma"], loai)
        canh_bao: list[dict] = []
        if cu is None:
            cu = self._chi_so_dau_dang_cho(ct, r["ma"], loai)
            if cu is None:
                ten = TEN_LOAI[loai]
                raise LoiNghiepVu(
                    f"Phòng {r['ma']} chưa có chỉ số {ten} đầu (số trên đồng hồ lúc bắt đầu dùng hệ thống), "
                    f"nên chưa tính được lượng {ten} đã dùng. KHÔNG ghi chỉ số {gia_tri}. Hỏi chủ trọ chỉ số {ten} "
                    f"tháng trước của phòng {r['ma']}; nếu {gia_tri} chính là số bắt đầu thì ghi nó làm chỉ số đầu "
                    f"(cap_nhat_phong với chi_so_dau_{loai})."
                )
            canh_bao.append({"ma": "CHO_CHI_SO_DAU", "muc": "canh_bao",
                             "thong_diep": f"Chỉ số {ten_l} đầu {cu} của {r['ma']} đang chờ duyệt: duyệt bản này sẽ duyệt luôn nó."})
            cb = billing.kiem_tra_chi_so(cu, gia_tri)
        else:
            cu, cb = self.kiem_tra_voi_ky_truoc(ct, ky, r["ma"], loai, gia_tri)
        if anh_key:  # số đọc từ ảnh mà vô lý → không tạo nháp; số chủ trọ tự gõ thì chỉ cảnh báo
            vo_ly = next((c for c in cb if c.ma in VO_LY), None)
            if vo_ly:
                raise LoiNghiepVu(
                    f"Số đọc từ ảnh ({gia_tri}) không hợp lý so với kỳ trước ({cu}): {vo_ly.thong_diep} "
                    "KHÔNG ghi chỉ số. Nhờ chủ trọ kiểm tra ảnh, gõ lại số đúng hoặc chụp lại rõ hơn."
                )
        if any(c.ma == "CHI_SO_GIAM" for c in cb):
            # Không lập được hóa đơn với số giảm → không tạo nháp (kể cả số chủ trọ tự gõ)
            raise LoiNghiepVu(
                f"Chỉ số {ten_l} {r['ma']} mới ({gia_tri}) NHỎ HƠN mốc kỳ trước ({cu}), KHÔNG ghi. "
                "Nhờ chủ trọ kiểm tra lại số (chỉ đọc các ô số trắng); nếu đồng hồ vừa được thay thì báo lại."
            )
        canh_bao += [{"ma": c.ma, "muc": c.muc, "thong_diep": c.thong_diep} for c in cb]
        hd = self.hoa_don(ct, ky, r["ma"])
        if hd is not None and hd["trang_thai"] == "da_thu":
            canh_bao.append({"ma": "HD_DA_THU", "muc": "canh_bao", "thong_diep":
                             f"Hóa đơn {K.ten_ky(ky)} của {r['ma']} đã thu đủ nên sẽ KHÔNG tính lại theo số này."})
        if do_tin_cay is not None and do_tin_cay < 0.7:
            canh_bao.append({"ma": "DOC_ANH_KHONG_CHAC", "muc": "canh_bao",
                             "thong_diep": f"AI đọc ảnh chưa chắc chắn ({do_tin_cay:.0%}). Hãy xem lại ảnh."})
        ten = "Điện" if loai == "dien" else "Nước"
        mo_ta = f"{ten} {r['ma']} {K.ten_ky(ky)}: {cu} → {gia_tri} (dùng {gia_tri - cu})"
        payload = {"ky": ky, "ma": r["ma"], "loai": loai, "gia_tri": gia_tri, "anh_key": anh_key, "do_tin_cay": do_tin_cay,
                   "anh_cat_key": anh_cat_key}
        d = self.tao_nhap(ct, "ghi_chi_so", payload, mo_ta, canh_bao)
        dau = self._id_chi_so_dau_dang_cho(ct, r["ma"], loai) if any(c["ma"] == "CHO_CHI_SO_DAU" for c in canh_bao) else None
        if dau:  # duyệt bản này = duyệt luôn chỉ số đầu trước (trước đây duyệt sai thứ tự thì lỗi)
            d["phu_thuoc"] = [dau]
            self.s.put(_pk(ct), f"NHAP#{d['id']}", d)
        return d

    def de_xuat_cap_nhat_phong(self, ct: str, ma, thay_doi: dict) -> dict:
        r = self.phong(ct, ma)
        p: dict = {"ma": r["ma"]}
        phan = []
        canh_bao: list[dict] = []
        # Người thuê dọn đi (quyết định 01/12): chỉ được khi đã trả ĐỦ tiền. Duyệt thì xóa thông tin người thuê và
        # MỌI hóa đơn của phòng; phòng trống làm lại từ đầu, chỉ giữ chỉ số công tơ.
        if thay_doi.get("tra_phong"):
            if not r.get("ten_nguoi_thue"):
                raise LoiNghiepVu(f"Phòng {r['ma']} đang trống, không có người thuê để trả phòng")
            self._chan_tra_phong_khi_con_no(ct, r["ma"])
            p["tra_phong"] = True
            so_hd = sum(1 for h in self.hoa_dons(ct) if h["phong"] == r["ma"])
            phan.append(f"trả phòng, xóa thông tin {r['ten_nguoi_thue']} (tên, SĐT, số người, số xe)"
                        + (f" và {so_hd} hóa đơn cũ" if so_hd else "") + ", phòng thành trống, giữ chỉ số công tơ")
        for k in thay_doi.get("xoa") or []:
            ten = {"sdt": "số điện thoại", "gia_phong": "giá phòng riêng"}.get(k)
            if ten is None:
                raise LoiNghiepVu(f"Không xóa được '{k}' (chỉ xóa được sdt, gia_phong; người thuê dọn đi thì dùng trả phòng)")
            if r.get(k) is not None:
                p.setdefault("xoa", []).append(k)
                phan.append(f"xóa {ten}")
        if thay_doi.get("so_nguoi") is not None:
            n = int(thay_doi["so_nguoi"])
            if not 1 <= n <= 10:
                raise LoiNghiepVu("Số người phải từ 1 đến 10")
            p["so_nguoi"] = n
            phan.append(f"số người {r.get('so_nguoi')} → {n}")
        if thay_doi.get("ten_nguoi_thue"):
            p["ten_nguoi_thue"] = str(thay_doi["ten_nguoi_thue"])[:80]
            phan.append(f"người thuê: {p['ten_nguoi_thue']}")
        if thay_doi.get("sdt"):
            p["sdt"] = str(thay_doi["sdt"])[:20]
            phan.append(f"SĐT: {p['sdt']}")
        if thay_doi.get("gia_phong") is not None:
            p["gia_phong"] = int(thay_doi["gia_phong"])
            phan.append(f"giá phòng riêng {vnd(p['gia_phong'])}")
        for x in thay_doi.get("so_luong_phi") or []:
            phi = self._phi_theo_so_luong(ct, x.get("ten"))
            n = int(x.get("so_luong"))
            if not 0 <= n <= 20:
                raise LoiNghiepVu(f"Số {phi['don_vi']} {phi['ten']} phải từ 0 đến 20")
            p.setdefault("so_luong_phi", {})[phi["ten"]] = n
            phan.append(f"{phi['ten']} {(r.get('so_luong_phi') or {}).get(phi['ten'], 'chưa khai')} → {n} {phi['don_vi']}")
        for loai in LOAI_CHI_SO:
            v = thay_doi.get(f"chi_so_dau_{loai}")
            if v is not None:
                v = int(v)
                if v < 0:
                    raise LoiNghiepVu("Chỉ số đầu không được âm")
                p.setdefault("chi_so_dau", {})[loai] = v
                phan.append(f"chỉ số {TEN_LOAI[loai]} đầu {v}")
        if not phan:
            raise LoiNghiepVu("Không có thông tin nào để cập nhật")
        return self.tao_nhap(ct, "cap_nhat_phong", p, f"Cập nhật {r['ma']}: " + ", ".join(phan), canh_bao)

    def de_xuat_dieu_chinh(self, ct: str, ma, mo_ta: str, so_tien: int, ky: str | None = None, cau_lenh: str = "") -> dict:
        ky = self._ky_ghi(ky)
        r = self.phong(ct, ma)
        so_tien = int(so_tien)
        if so_tien == 0 or abs(so_tien) > 50_000_000:
            raise LoiNghiepVu("Số tiền điều chỉnh không hợp lệ")
        mo_ta = str(mo_ta or "").strip() or ("Cộng thêm" if so_tien > 0 else "Giảm trừ")
        canh_bao = []
        # Hóa đơn đã thu đủ thì không tính lại nữa → khoản điều chỉnh sẽ "mất tích" (kể cả kỳ hiện tại).
        # Chuyển sang kỳ gần nhất mà hóa đơn chưa thu đủ (tối đa tháng sau), ghi rõ là cho kỳ nào.
        ky_goc, gioi_han = ky, K.ky_sau(self.ky_hien_tai())
        while ky < gioi_han and (self.hoa_don(ct, ky, r["ma"]) or {}).get("trang_thai") == "da_thu":
            ky = K.ky_sau(ky) if ky >= self.ky_hien_tai() else self.ky_hien_tai()
        if ky != ky_goc:
            if K.ten_ky(ky_goc) not in mo_ta:
                mo_ta = f"{mo_ta} ({K.ten_ky(ky_goc)})"
            canh_bao.append({"ma": "CHUYEN_KY", "muc": "canh_bao", "thong_diep":
                             f"Hóa đơn {K.ten_ky(ky_goc)} đã thu đủ nên khoản này được tính vào {K.ten_ky(ky)}."})
        dau = "+" if so_tien > 0 else "−"
        nhap = self.tao_nhap(
            ct, "dieu_chinh",
            {"ky": ky, "ma": r["ma"], "mo_ta": mo_ta[:120], "so_tien": so_tien, "cau_lenh": cau_lenh[:300]},
            f"{r['ma']} {K.ten_ky(ky)}: {dau}{vnd(abs(so_tien))} — {mo_ta}",
            canh_bao,
        )
        return nhap

    def de_xuat_hoa_don_rieng(self, ct: str, ma, mo_ta: str, so_tien: int) -> dict:
        """Hóa đơn RIÊNG một khoản, số tiền do CHỦ TRỌ nói (tiền cọc, phí sửa chữa thu riêng, khoản lẻ ngoài kỳ).
        Không thay hóa đơn tháng: có mã TR…, link và mã QR riêng, nằm trong sổ nợ của phòng. Tạo bản nháp chờ duyệt."""
        r = self.phong(ct, ma)
        so_tien = int(so_tien)
        if so_tien < 1_000 or so_tien > 200_000_000:
            raise LoiNghiepVu("Số tiền hóa đơn riêng phải từ 1.000đ đến 200.000.000đ")
        mo_ta = re.sub(r"\s+", " ", str(mo_ta or "")).strip()[:80]
        if not mo_ta:
            raise LoiNghiepVu("Hóa đơn riêng cần ghi rõ thu khoản gì (vd tiền cọc, phí sửa khóa). Hỏi lại chủ trọ")
        canh_bao = []
        if not r.get("ten_nguoi_thue"):
            canh_bao.append({"ma": "PHONG_TRONG", "muc": "canh_bao", "thong_diep": f"{r['ma']} đang trống, chưa có người thuê."})
        return self.tao_nhap(
            ct, "hoa_don_rieng", {"ma": r["ma"], "mo_ta": mo_ta, "so_tien": so_tien},
            f"Hóa đơn riêng {r['ma']}: {mo_ta}, {vnd(so_tien)}",
            canh_bao,
        )

    def _ap_hoa_don_rieng(self, ct: str, p: dict) -> str:
        r = self.phong(ct, p["ma"])
        ky = self.ky_hien_tai()
        sk = f"HD#{ky}#{r['ma']}#R{_id()[:8]}"
        hd = {
            "ma_hd": billing.tao_ma_hoa_don(), "token": billing.tao_token_link(), "da_thu": 0,
            "tao_luc": self.now().isoformat(), "ky": ky, "phong": r["ma"], "ten_nguoi_thue": r.get("ten_nguoi_thue"),
            "rieng": True, "sk": sk, "mo_ta": p["mo_ta"],
            "dong": [{"ma": "RIENG", "mo_ta": p["mo_ta"], "so_luong": 1, "don_gia": p["so_tien"], "thanh_tien": p["so_tien"]}],
            "tong": p["so_tien"], "trang_thai": "chua_thu",
        }
        ref = {"ct": ct, "ky": ky, "ma": r["ma"], "sk": sk}
        self.s.put(f"MAHD#{hd['ma_hd']}", "-", ref)
        self.s.put(f"TOKEN#{hd['token']}", "-", ref)
        self.s.put(_pk(ct), sk, hd)
        return f"Đã lập hóa đơn riêng {hd['ma_hd']} cho {r['ma']}: {p['mo_ta']}, {vnd(p['so_tien'])}"

    def de_xuat_thu_tien(self, ct: str, ma, so_tien: int | None = None, ky: str | None = None) -> dict:
        """Chủ trọ báo người thuê ĐÃ TRẢ tiền (tiền mặt, hoặc chuyển khoản không tự khớp). Tạo bản nháp chờ duyệt.
        Số tiền do CODE tính từ hóa đơn còn nợ: bỏ trống so_tien = trả đủ mọi khoản còn nợ của phòng (hoặc của kỳ ky);
        có so_tien = chia vào các hóa đơn còn nợ, cũ trước. Trả nhiều hơn số nợ thì báo lỗi, không đoán."""
        r = self.phong(ct, ma)
        if ky is not None and not K.hop_le(ky):
            raise LoiNghiepVu("Kỳ phải có dạng YYYY-MM")
        con_no = sorted(
            (h for h in self.hoa_dons(ct, ky) if h["phong"] == r["ma"] and int(h["tong"]) > int(h["da_thu"])),
            key=lambda h: h["ky"],
        )
        if not con_no:
            ky_txt = f" {K.ten_ky(ky)}" if ky else ""
            raise LoiNghiepVu(f"{r['ma']} không còn nợ hóa đơn nào{ky_txt}, không có gì để ghi thu")
        tong_no = sum(int(h["tong"]) - int(h["da_thu"]) for h in con_no)
        can_thu = tong_no if so_tien is None else int(so_tien)
        if can_thu <= 0:
            raise LoiNghiepVu("Số tiền thu phải dương")
        if can_thu > tong_no:
            raise LoiNghiepVu(f"{r['ma']} chỉ còn nợ {vnd(tong_no)}, ít hơn {vnd(can_thu)}. Hỏi lại chủ trọ số tiền đã nhận")
        cac_khoan, con = [], can_thu
        for h in con_no:
            if con <= 0:
                break
            phan = min(con, int(h["tong"]) - int(h["da_thu"]))
            cac_khoan.append({"ma_hd": h["ma_hd"], "ky": h["ky"], "so_tien": phan})
            con -= phan
        ky_txt = ", ".join(K.ten_ky(x["ky"]).lower() for x in cac_khoan)
        du = " (trả đủ)" if can_thu == tong_no else f" (còn nợ {vnd(tong_no - can_thu)})"
        return self.tao_nhap(
            ct, "thu_tien", {"ma": r["ma"], "khoan": cac_khoan},
            f"{r['ma']}: đã thu {vnd(can_thu)} tiền phòng {ky_txt}{du}",
            [],
        )

    def de_xuat_lap_hoa_don(self, ct: str, ky: str | None = None, phongs: list | None = None) -> dict:
        """
        Nháp lập hóa đơn kỳ `ky` cho các phòng `phongs` (trống = mọi phòng). Bỏ qua phòng đã có hóa đơn đúng số
        hoặc đã thu đủ; phòng đã có hóa đơn nhưng dữ liệu đổi thì ghi là "cập nhật".
        """
        ky = self._ky_ghi(ky)
        chon = {chuan_hoa_ma_phong(x) for x in phongs} if phongs else None
        if chon:
            for m in chon:
                self.phong(ct, m)  # báo lỗi nếu phòng không tồn tại
        for n in self.nhaps(ct):
            pl = n.get("payload") or {}
            if n["loai"] == "lap_hoa_don" and pl.get("ky") == ky:
                cu = {x["ma"] for x in pl.get("xem_truoc") or []}
                if chon is None or chon <= cu:
                    raise LoiNghiepVu(f"Đang có bản nháp lập hóa đơn {K.ten_ky(ky)} chờ duyệt ({n['mo_ta']}). "
                                      "KHÔNG tạo thêm; nhắc chủ trọ vào Chờ duyệt bấm Duyệt.")
        xem = [{**x, "ly_do": self.ly_do_day_du(ct, ky, x["ma"], x["ly_do"])}
               for x in self.xem_truoc_hoa_don(ct, ky) if chon is None or x["ma"] in chon]
        duoc, thieu, da_co = [], [], []
        for x in xem:
            if x["tong"] is None:
                if x["ly_do"] != "phòng trống" or chon:
                    thieu.append(x)
                continue
            hd = self.hoa_don(ct, ky, x["ma"])
            if hd is not None and (hd["trang_thai"] == "da_thu" or hd["tong"] == x["tong"]):
                da_co.append(f"{x['ma']} ({vnd(hd['tong'])}, {'đã thu đủ' if hd['trang_thai'] == 'da_thu' else 'chưa thu đủ'})")
                continue
            duoc.append({**x, "cap_nhat": hd is not None})
        if not duoc:
            ly_do = [f"{x['ma']}: {x['ly_do']}" for x in thieu]
            if da_co:
                ly_do.append("đã lập rồi, không cần lập lại: " + ", ".join(da_co))
            raise LoiNghiepVu(f"Không có hóa đơn {K.ten_ky(ky)} nào cần lập. " + "; ".join(ly_do))
        tong = sum(x["tong"] for x in duoc)
        moi = [x for x in duoc if not x["cap_nhat"]]
        sua = [x for x in duoc if x["cap_nhat"]]
        phan = ([f"lập {len(moi)} hóa đơn"] if moi else []) + ([f"cập nhật {len(sua)} hóa đơn ({', '.join(x['ma'] for x in sua)})"] if sua else [])
        mo_ta = f"{', '.join(phan).capitalize()} {K.ten_ky(ky)}" + (f" ({', '.join(x['ma'] for x in duoc)})" if chon else "") + f", tổng {vnd(tong)}"
        canh_bao = [{"ma": "THIEU_DU_LIEU", "muc": "canh_bao", "thong_diep": f"{x['ma']} chưa lập được: {x['ly_do']}"} for x in thieu]
        for x in duoc:
            chua_khai = self.thieu_so_luong_phi(ct, self.phong(ct, x["ma"]))
            if chua_khai:
                canh_bao.append({"ma": "CHUA_KHAI_SO_LUONG", "muc": "canh_bao",
                                 "thong_diep": f"{x['ma']} chưa khai số lượng {', '.join(chua_khai)} nên đang tính 0"})
        return self.tao_nhap(ct, "lap_hoa_don", {"ky": ky, "xem_truoc": duoc}, mo_ta, canh_bao)

    # ---------- áp dụng bản nháp ----------

    def _ap_tao_nha_tro(self, ct: str, p: dict) -> str:
        prof = self.profile(ct)
        prof["bang_gia"] = p["bang_gia"]
        self.luu_profile(ct, prof)
        moi = 0
        for i in range(1, p["so_phong"] + 1):
            if self.s.get(_pk(ct), f"PHONG#P{i}") is None:
                self.luu_phong(ct, {"ma": f"P{i}", "so_nguoi": 1, "ten_nguoi_thue": None, "sdt": None,
                                    "gia_phong": None, "chi_so_dau": {"dien": None, "nuoc": None}})
                moi += 1
        return f"Đã lưu bảng giá, tạo thêm {moi} phòng"

    def _ap_ghi_chi_so(self, ct: str, p: dict) -> str:
        ten = TEN_LOAI[p["loai"]]
        cu = self.moc_truoc(ct, p["ky"], p["ma"], p["loai"])
        if cu is None:  # nháp tạo khi chỉ số đầu còn chờ duyệt
            raise LoiNghiepVu(f"Phòng {p['ma']} chưa có chỉ số {ten} đầu: duyệt bản nháp chỉ số đầu trước, rồi duyệt chỉ số này.")
        if int(p["gia_tri"]) < cu:  # mốc đã đổi kể từ lúc tạo nháp
            raise LoiNghiepVu(f"Chỉ số {ten} {p['ma']} ({p['gia_tri']}) nhỏ hơn mốc hiện tại ({cu}). Bấm Bỏ và ghi lại số đúng.")
        self.s.put(_pk(ct), f"CHISO#{p['ky']}#{p['ma']}#{p['loai']}", {
            "ky": p["ky"], "ma": p["ma"], "loai": p["loai"], "gia_tri": p["gia_tri"],
            "anh_key": p.get("anh_key"), "do_tin_cay": p.get("do_tin_cay"), "anh_cat_key": p.get("anh_cat_key"),
        })
        self._xoa_cache(ct)
        return "Đã ghi chỉ số" + self._tinh_lai_bao(ct, p["ky"], p["ma"])

    def _tinh_lai_bao(self, ct: str, ky: str, ma: str) -> str:
        """Tính lại hóa đơn nếu có; trả câu báo thêm khi hóa đơn đã thu đủ nên KHÔNG đổi."""
        hd = self.hoa_don(ct, ky, ma)
        if hd is None:
            return ""
        if hd["trang_thai"] == "da_thu":
            return f" (hóa đơn {K.ten_ky(ky)} của {ma} đã thu đủ nên không tính lại)"
        self._luu_hoa_don(ct, ky, ma)
        return f", đã tính lại hóa đơn {K.ten_ky(ky)} của {ma}"

    def _ap_cap_nhat_phong(self, ct: str, p: dict) -> str:
        r = self.phong(ct, p["ma"])
        if p.get("tra_phong"):  # làm TRƯỚC: cùng bản nháp có thể kèm người thuê mới (đổi người thuê)
            self._chan_tra_phong_khi_con_no(ct, r["ma"])  # từ lúc soạn nháp tới lúc duyệt có thể đã lập hóa đơn mới
            self._xoa_hoa_don_phong(ct, r["ma"])
            r.update(ten_nguoi_thue=None, sdt=None, so_nguoi=1, so_luong_phi={})
        for k in p.get("xoa") or []:
            r[k] = None
        for k in ("so_nguoi", "ten_nguoi_thue", "sdt", "gia_phong"):
            if k in p:
                r[k] = p[k]
        if "chi_so_dau" in p:
            r["chi_so_dau"] = {**(r.get("chi_so_dau") or {}), **p["chi_so_dau"]}
        if "so_luong_phi" in p:
            r["so_luong_phi"] = {**(r.get("so_luong_phi") or {}), **p["so_luong_phi"]}
        self.luu_phong(ct, r)
        return f"Đã cập nhật {r['ma']}" + self._tinh_lai_bao(ct, self.ky_hien_tai(), r["ma"])

    def _chan_tra_phong_khi_con_no(self, ct: str, ma: str) -> None:
        no = sum(int(h["tong"]) - int(h["da_thu"]) for h in self.hoa_dons(ct) if h["phong"] == ma and h["tong"] > h["da_thu"])
        if no:
            raise LoiNghiepVu(f"{ma} còn nợ {vnd(no)}. Người thuê phải trả đủ (ghi thu hoặc duyệt biên lai) rồi mới trả phòng được")

    def _xoa_hoa_don_phong(self, ct: str, ma: str) -> int:
        """Trả phòng (đã trả đủ tiền): xóa MỌI hóa đơn của phòng (cả hóa đơn riêng), mã chuyển khoản và link của chúng,
        khoản cộng/trừ từ kỳ đang thu trở đi, và bản nháp đang chờ gắn với phòng. Chỉ số công tơ giữ nguyên."""
        n = 0
        for h in self.hoa_dons(ct):
            if h["phong"] != ma:
                continue
            self.s.delete(_pk(ct), h.get("sk") or f"HD#{h['ky']}#{ma}")
            self.s.delete(f"MAHD#{h['ma_hd']}", "-")
            self.s.delete(f"TOKEN#{h['token']}", "-")
            n += 1
        ky = self.ky_hien_tai()
        for sk in self.s.keys(_pk(ct)):  # khóa DC#{ky}#{phong}#{id}
            if sk.startswith("DC#"):
                _, k, m, _ = sk.split("#", 3)
                if m == ma and k >= ky:
                    self.s.delete(_pk(ct), sk)
        for d in self.nhaps(ct):
            if d["loai"] in ("thu_tien", "huy_thu", "bien_lai", "hoa_don_rieng", "dieu_chinh") and d["payload"].get("ma") == ma:
                self.s.delete(_pk(ct), f"NHAP#{d['id']}")
        return n

    def _ap_dieu_chinh(self, ct: str, p: dict) -> str:
        self.s.put(_pk(ct), f"DC#{p['ky']}#{p['ma']}#{_id()}", {
            "ky": p["ky"], "ma": p["ma"], "mo_ta": p["mo_ta"], "so_tien": p["so_tien"], "cau_lenh": p.get("cau_lenh", ""),
        })
        return "Đã thêm khoản điều chỉnh" + self._tinh_lai_bao(ct, p["ky"], p["ma"])

    def _ap_thu_tien(self, ct: str, p: dict) -> str:
        """Ghi thu từng hóa đơn. Từ lúc soạn nháp tới lúc duyệt, tiền có thể đã về (chuyển khoản tự khớp, bấm thu tay):
        chỉ thu phần CÒN nợ lúc duyệt, không bao giờ thu quá."""
        da, bo = 0, []
        for k in p["khoan"]:
            found = self.tra_hoa_don_theo_ma(k["ma_hd"])
            hd = found[1] if found and found[0] == ct else None
            con = int(hd["tong"]) - int(hd["da_thu"]) if hd else 0
            if con <= 0:
                bo.append(K.ten_ky(k["ky"]).lower())
                continue
            phan = min(int(k["so_tien"]), con)
            self.ghi_thu(ct, k["ma_hd"], phan, nguon="tro_ly")
            da += phan
        bao = f"Đã ghi thu {vnd(da)} cho {p['ma']}" if da else f"{p['ma']} không còn gì để thu"
        if bo:
            bao += f" ({', '.join(bo)} đã thu đủ từ trước nên bỏ qua)"
        return bao

    def _ap_lap_hoa_don(self, ct: str, p: dict) -> str:
        """Chỉ các phòng trong bản nháp; tính lại với dữ liệu mới nhất; KHÔNG đụng hóa đơn đã thu đủ."""
        n, bo = 0, []
        for ma in [x["ma"] for x in p.get("xem_truoc") or []]:
            hd = self.hoa_don(ct, p["ky"], ma)
            if hd is not None and hd["trang_thai"] == "da_thu":
                bo.append(ma)
                continue
            if self._luu_hoa_don(ct, p["ky"], ma):
                n += 1
            else:
                bo.append(ma)
        if n == 0:
            raise LoiNghiepVu("Không lập được hóa đơn nào (dữ liệu đã đổi kể từ lúc tạo nháp). Bấm Bỏ rồi nhờ trợ lý lập lại.")
        return f"Đã lập {n} hóa đơn" + (f", bỏ qua {', '.join(bo)}" if bo else "")

    # ---------- hóa đơn ----------

    def dieu_chinhs(self, ct: str, ky: str, ma: str) -> list[dict]:
        return self.s.query(_pk(ct), f"DC#{ky}#{ma}#")

    def tinh_cho_phong(self, ct: str, ky: str, ma: str) -> tuple[billing.HoaDonTinh | None, str]:
        bg = self.bang_gia(ct)
        if bg is None:
            return None, "chưa có bảng giá"
        r = self.phong(ct, ma)
        if not r.get("ten_nguoi_thue"):
            return None, "phòng trống"
        # Báo MỌI chỉ số còn thiếu một lần (lỗi thật benchmark 30/11: chỉ báo thiếu điện → AI chỉ xin số điện,
        # chủ trọ gửi xong lại bị hỏi tiếp số nước)
        dien = self.chi_so(ct, ky, ma, "dien")
        moi_nuoc = self.chi_so(ct, ky, ma, "nuoc") if bg.cach_tinh_nuoc is CachTinhNuoc.THEO_KHOI else 0
        thieu = [ten for ten, v in (("điện", dien), ("nước", moi_nuoc)) if v is None]
        if thieu:
            return None, "chưa có chỉ số " + " và ".join(thieu)
        nuoc = None
        if bg.cach_tinh_nuoc is CachTinhNuoc.THEO_KHOI:
            nuoc = ChiSo(self.chi_so_truoc(ct, ky, ma, "nuoc"), moi_nuoc)
        dv = DauVaoHoaDon(
            so_nguoi=int(r.get("so_nguoi") or 1),
            dien=ChiSo(self.chi_so_truoc(ct, ky, ma, "dien"), dien),
            nuoc=nuoc,
            gia_phong=r.get("gia_phong"),
            so_luong_phi=tuple(sorted((k, int(v)) for k, v in (r.get("so_luong_phi") or {}).items())),
            dieu_chinh=tuple(DieuChinh(d["mo_ta"], int(d["so_tien"])) for d in self.dieu_chinhs(ct, ky, ma)),
        )
        try:
            return billing.tinh_hoa_don(bg, dv), ""
        except BillingError as e:
            return None, str(e)

    def xem_truoc_hoa_don(self, ct: str, ky: str) -> list[dict]:
        out = []
        for r in self.phongs(ct):
            hd, ly_do = self.tinh_cho_phong(ct, ky, r["ma"])
            out.append({"ma": r["ma"], "tong": hd.tong if hd else None, "ly_do": ly_do})
        return out

    def hoa_don(self, ct: str, ky: str, ma: str) -> dict | None:
        return self.s.get(_pk(ct), f"HD#{ky}#{ma}")

    def hoa_dons(self, ct: str, ky: str | None = None) -> list[dict]:
        return self.s.query(_pk(ct), f"HD#{ky}#" if ky else "HD#")

    def _luu_hoa_don(self, ct: str, ky: str, ma: str) -> bool:
        hd_tinh, _ = self.tinh_cho_phong(ct, ky, ma)
        if hd_tinh is None:
            return False
        cu = self.hoa_don(ct, ky, ma)
        if cu is None:
            cu = {"ma_hd": billing.tao_ma_hoa_don(), "token": billing.tao_token_link(), "da_thu": 0,
                  "tao_luc": self.now().isoformat()}
            self.s.put(f"MAHD#{cu['ma_hd']}", "-", {"ct": ct, "ky": ky, "ma": ma})
            self.s.put(f"TOKEN#{cu['token']}", "-", {"ct": ct, "ky": ky, "ma": ma})
        r = self.phong(ct, ma)
        hd = {
            **cu,
            "ky": ky,
            "phong": ma,
            "ten_nguoi_thue": r.get("ten_nguoi_thue"),
            "dong": [d.__dict__ for d in hd_tinh.dong],
            "tong": hd_tinh.tong,
            "cap_nhat_luc": self.now().isoformat(),
        }
        hd["trang_thai"] = _trang_thai(hd["tong"], hd["da_thu"])
        self.s.put(_pk(ct), f"HD#{ky}#{ma}", hd)
        return True

    def tra_hoa_don_theo_ma(self, ma_hd: str) -> tuple[str, dict] | None:
        ref = self.s.get(f"MAHD#{ma_hd}", "-")
        if ref is None:
            return None
        hd = self._hoa_don_theo_ref(ref)
        return (ref["ct"], hd) if hd else None

    def tra_hoa_don_theo_token(self, token: str) -> tuple[str, dict] | None:
        ref = self.s.get(f"TOKEN#{token}", "-")
        if ref is None:
            return None
        hd = self._hoa_don_theo_ref(ref)
        return (ref["ct"], hd) if hd else None

    def _hoa_don_theo_ref(self, ref: dict) -> dict | None:
        """Hóa đơn tháng: khóa HD#{ky}#{phong}. Hóa đơn riêng: khóa ghi sẵn trong ref["sk"]."""
        if ref.get("sk"):
            return self.s.get(_pk(ref["ct"]), ref["sk"])
        return self.hoa_don(ref["ct"], ref["ky"], ref["ma"])

    def ghi_thu(self, ct: str, ma_hd: str, so_tien: int, gd_id: str | None = None, nguon: str | None = None) -> dict:
        found = self.tra_hoa_don_theo_ma(ma_hd)
        if found is None or found[0] != ct:
            raise LoiNghiepVu(f"Không tìm thấy hóa đơn {ma_hd}")
        _, hd = found
        if so_tien <= 0:
            raise LoiNghiepVu("Số tiền thu phải dương")
        if gd_id is None and int(hd["da_thu"]) >= int(hd["tong"]):  # ghi thu tay (tiền mặt) 2 lần / 2 máy
            raise LoiNghiepVu(f"Hóa đơn {ma_hd} đã thu đủ rồi")
        hd["da_thu"] = int(hd["da_thu"]) + so_tien
        hd["trang_thai"] = _trang_thai(hd["tong"], hd["da_thu"])
        hd.setdefault("lich_su_thu", []).append({"so_tien": so_tien, "gd_id": gd_id, "luc": self.now().isoformat()})
        self.s.put(_pk(ct), hd.get("sk") or f"HD#{hd['ky']}#{hd['phong']}", hd)
        self._ghi_so_thu(ct, hd, so_tien, nguon or ("chuyen_khoan" if gd_id else "tien_mat"), gd_id)
        return hd

    # ---------- sổ thu: MỌI khoản tiền đã nhận, chỉ thêm, không sửa / xóa ----------
    # Hóa đơn có thể bị xóa (trả phòng), sổ thu thì không: là sự thật "đã nhận bao nhiêu, lúc nào, của ai".
    # Khóa THU#{lúc ISO}#{id} nên đọc theo khoảng ngày bằng tiền tố. Hủy ghi thu = một dòng ÂM (giữ dấu vết).

    NGUON_THU = ("tien_mat", "bien_lai", "tro_ly", "chuyen_khoan", "huy")

    def _luc_gd(self, ct: str, gd_id: str | None) -> str | None:
        """Thời điểm tiền về theo giao dịch ngân hàng ("2026-10-05 09:00:00") → ISO giờ VN; không có thì None."""
        if not gd_id:
            return None
        gd = self.s.get(_pk(ct), f"GD#{gd_id}") or {}
        try:
            dt = datetime.strptime(str(gd.get("thoi_gian") or "")[:19], "%Y-%m-%d %H:%M:%S")
            return dt.replace(tzinfo=self.now().tzinfo).isoformat()
        except ValueError:
            return None

    def _ghi_so_thu(self, ct: str, hd: dict, so_tien: int, nguon: str, gd_id: str | None = None, luc: str | None = None) -> None:
        luc = luc or (self._luc_gd(ct, gd_id) if nguon == "chuyen_khoan" else None) or self.now().isoformat()
        self.s.put(_pk(ct), f"THU#{luc}#{_id()[:8]}", {
            "luc": luc, "so_tien": int(so_tien), "nguon": nguon if nguon in self.NGUON_THU else "tien_mat",
            "phong": hd["phong"], "ten_nguoi_thue": hd.get("ten_nguoi_thue"), "ma_hd": hd["ma_hd"], "ky": hd["ky"],
            "khoan": hd.get("mo_ta") if hd.get("rieng") else f"Tiền phòng {K.ten_ky(hd['ky']).lower()}",
        })

    def so_thu(self, ct: str, tu: str | None = None, den: str | None = None) -> list[dict]:
        """Các khoản đã nhận trong [tu, den] (YYYY-MM-DD, tính cả hai đầu), mới nhất trước."""
        self._chep_so_thu_cu(ct)
        ra = [x for x in self.s.query(_pk(ct), "THU#")
              if (not tu or x["luc"][:10] >= tu) and (not den or x["luc"][:10] <= den)]
        return sorted(ra, key=lambda x: x["luc"], reverse=True)[:5000]

    def _chep_so_thu_cu(self, ct: str) -> None:
        """Một lần cho dữ liệu có từ trước khi có sổ thu: chép từ lịch sử thu của các hóa đơn còn lại."""
        if self.s.get(_pk(ct), "SOTHU#CHEP") is not None:
            return
        if not self.s.query(_pk(ct), "THU#"):
            for hd in self.hoa_dons(ct):
                for x in hd.get("lich_su_thu") or []:
                    nguon = "huy" if x.get("huy") else ("chuyen_khoan" if x.get("gd_id") else "tien_mat")
                    luc = (self._luc_gd(ct, x.get("gd_id")) if nguon == "chuyen_khoan" else None) or x.get("luc")
                    self._ghi_so_thu(ct, hd, int(x["so_tien"]), nguon, x.get("gd_id"), luc)
        self.s.put(_pk(ct), "SOTHU#CHEP", {"luc": self.now().isoformat()})

    # ---------- biên lai người thuê gửi (thay SePay) ----------

    MAX_BIEN_LAI = 5  # mỗi hóa đơn: chặn gửi tràn lan (mỗi lần gửi tốn một lượt đọc ảnh của chủ trọ)

    def kiem_tra_gui_bien_lai(self, ct: str, hd: dict) -> None:
        if int(hd["tong"]) - int(hd["da_thu"]) <= 0:
            raise LoiNghiepVu("Hóa đơn này đã thanh toán đủ")
        if int(hd.get("so_bien_lai", 0)) >= self.MAX_BIEN_LAI:
            raise LoiNghiepVu("Hóa đơn này đã gửi nhiều biên lai. Bạn liên hệ chủ trọ giúp mình nhé")

    def bao_chuyen_khoan(self, ct: str, ma_hd: str, anh_key: str, doc: dict | None) -> dict:
        """Người thuê bấm "đã chuyển khoản" và gửi biên lai. Code đối chiếu những gì AI đọc được với hóa đơn và
        tài khoản nhận tiền, rồi tạo BẢN NHÁP cho chủ trọ duyệt. Không bao giờ tự ghi thu: biên lai làm giả được,
        chủ trọ phải xem app ngân hàng của mình."""
        f = self.tra_hoa_don_theo_ma(ma_hd)
        if f is None or f[0] != ct:
            raise LoiNghiepVu("Không tìm thấy hóa đơn")
        hd = f[1]
        self.kiem_tra_gui_bien_lai(ct, hd)
        con = int(hd["tong"]) - int(hd["da_thu"])
        doc = doc or {}
        cb: list[dict] = []

        def canh(ma: str, tb: str) -> None:
            cb.append({"ma": ma, "muc": "canh_bao", "thong_diep": tb})

        if not doc or all(v in (None, "") for v in doc.values()):  # lỗi, hết lượt, hoặc mô hình trả rỗng
            doc = {}
            canh("CHUA_DOC", "AI chưa đọc được biên lai (lỗi hoặc hết lượt). Anh/chị xem ảnh và app ngân hàng.")
        else:
            if doc.get("la_bien_lai") is False:
                canh("KHONG_PHAI_BIEN_LAI", "Ảnh này không giống biên lai chuyển khoản.")
            if doc.get("thanh_cong") is False:
                canh("CHUA_THANH_CONG", "Biên lai ghi giao dịch chưa thành công hoặc đang xử lý.")
            so = doc.get("so_tien")
            if so is None:
                canh("KHONG_RO_SO_TIEN", "Không đọc được số tiền trên biên lai.")
            elif so != con:
                canh("LECH_SO_TIEN", f"Biên lai ghi {vnd(so)}, hóa đơn còn {vnd(con)}.")
            if ma_hd not in billing.tim_ma_trong_noi_dung(str(doc.get("noi_dung") or "")):
                canh("THIEU_MA", f"Nội dung chuyển khoản không có mã hóa đơn {ma_hd}.")
            tk_ct = re.sub(r"\D", "", str(((self.profile(ct).get("ngan_hang") or {}).get("so_tk")) or ""))
            tk_bl = re.sub(r"[^\d]", "", str(doc.get("so_tai_khoan_nhan") or ""))
            if tk_ct and len(tk_bl) >= 3 and not tk_ct.endswith(tk_bl[-4:] if len(tk_bl) >= 4 else tk_bl):
                canh("SAI_TAI_KHOAN", f"Số tài khoản nhận trên biên lai ({doc.get('so_tai_khoan_nhan')}) không khớp tài khoản của anh/chị.")
            if doc.get("dau_hieu_bat_thuong"):
                canh("NGHI_SUA", f"AI thấy dấu hiệu bất thường: {str(doc['dau_hieu_bat_thuong'])[:160]}")
        so_tien = min(int(doc.get("so_tien") or con), con)
        ten = hd.get("mo_ta") if hd.get("rieng") else K.ten_ky(hd["ky"]).lower()
        # Một hóa đơn chỉ giữ MỘT biên lai đang chờ: gửi lại thì thay bản cũ
        cu = (hd.get("bien_lai_cho") or {}).get("nhap_id")
        if cu:
            self.s.delete(_pk(ct), f"NHAP#{cu}")
        d = self.tao_nhap(
            ct, "bien_lai",
            {"ma": hd["phong"], "ma_hd": ma_hd, "ky": hd["ky"], "so_tien": so_tien, "anh_key": anh_key,
             "doc": {k: doc.get(k) for k in ("so_tien", "thoi_gian", "noi_dung", "ten_nguoi_nhan", "so_tai_khoan_nhan",
                                              "ngan_hang", "ma_giao_dich")}},
            f"{hd['phong']} báo đã chuyển khoản {ten}: {vnd(so_tien)}"
            + (" (biên lai khớp hóa đơn)" if not cb else "") + ". Xem app ngân hàng đã nhận tiền chưa rồi mới duyệt",
            cb,
        )
        hd["bien_lai_cho"] = {"nhap_id": d["id"], "luc": self.now().isoformat()}
        hd["so_bien_lai"] = int(hd.get("so_bien_lai", 0)) + 1
        # Giữ lại MỌI biên lai đã gửi trên hóa đơn: chủ trọ xem lại, đối chiếu tay bất cứ lúc nào (kể cả sau khi duyệt / bỏ)
        hd.setdefault("bien_lai_ds", []).append({"key": anh_key, "luc": self.now().isoformat(), "so_tien_doc": doc.get("so_tien")})
        self._luu_hd(ct, hd)
        return d

    def _bo_cho_xac_nhan(self, ct: str, ma_hd: str, nhap_id: str | None = None) -> None:
        f = self.tra_hoa_don_theo_ma(ma_hd)
        if f and f[0] == ct and f[1].get("bien_lai_cho"):
            if nhap_id is None or f[1]["bien_lai_cho"].get("nhap_id") == nhap_id:
                f[1].pop("bien_lai_cho", None)
                self._luu_hd(ct, f[1])

    def _ap_bien_lai(self, ct: str, p: dict) -> str:
        f = self.tra_hoa_don_theo_ma(p["ma_hd"])
        if f is None or f[0] != ct:
            raise LoiNghiepVu("Không tìm thấy hóa đơn")
        con = int(f[1]["tong"]) - int(f[1]["da_thu"])
        self._bo_cho_xac_nhan(ct, p["ma_hd"])
        if con <= 0:
            return f"Hóa đơn {p['ma_hd']} đã thu đủ từ trước"
        hd = self.ghi_thu(ct, p["ma_hd"], min(int(p["so_tien"]), con), nguon="bien_lai")
        return f"Đã ghi thu {vnd(min(int(p['so_tien']), con))} cho {p['ma']} theo biên lai" + (
            f", còn {vnd(hd['tong'] - hd['da_thu'])}" if hd["tong"] > hd["da_thu"] else "")

    # ---------- hủy ghi thu (ghi nhầm "đã thu") ----------

    @staticmethod
    def cac_khoan_da_thu(hd: dict) -> dict:
        """Số tiền đang tính là đã thu của hóa đơn, theo nguồn: None = ghi tay (tiền mặt / nút / trợ lý), còn lại = mã
        giao dịch tiền về đã khớp. Cộng cả các dòng âm của những lần hủy trước."""
        theo: dict = {}
        for x in hd.get("lich_su_thu") or []:
            theo[x.get("gd_id")] = theo.get(x.get("gd_id"), 0) + int(x["so_tien"])
        return {k: v for k, v in theo.items() if v > 0}

    def _luu_hd(self, ct: str, hd: dict) -> None:
        self.s.put(_pk(ct), hd.get("sk") or f"HD#{hd['ky']}#{hd['phong']}", hd)

    def _tru_thu(self, ct: str, hd: dict, so_tien: int, gd_id: str | None) -> None:
        hd["da_thu"] = max(0, int(hd["da_thu"]) - so_tien)
        hd["trang_thai"] = _trang_thai(hd["tong"], hd["da_thu"])
        hd.setdefault("lich_su_thu", []).append({"so_tien": -so_tien, "gd_id": gd_id, "huy": True, "luc": self.now().isoformat()})
        self._luu_hd(ct, hd)
        self._ghi_so_thu(ct, hd, -so_tien, "huy", gd_id)

    def bo_khop_giao_dich(self, ct: str, gd_id: str) -> dict:
        """Khớp nhầm: trả tiền của giao dịch khỏi MỌI hóa đơn nó đã chia vào, giao dịch quay về 'Chưa khớp'
        (khớp lại hoặc bỏ qua ở trang Tiền về). Giao dịch là tiền thật đã về: không xóa."""
        gd = self.s.get(_pk(ct), f"GD#{gd_id}")
        if gd is None or gd.get("trang_thai") != "da_khop":
            raise LoiNghiepVu("Giao dịch này không ở trạng thái đã khớp")
        for pb in gd.get("phan_bo") or []:
            f = self.tra_hoa_don_theo_ma(pb["ma_hd"])
            if f and f[0] == ct:
                con = self.cac_khoan_da_thu(f[1]).get(gd_id, 0)
                if con > 0:
                    self._tru_thu(ct, f[1], min(con, int(pb["so_tien"])), gd_id)
        gd = {**gd, "trang_thai": "chua_khop", "hoa_don": [], "phan_bo": [], "khop_boi": None,
              "ghi_chu": "Đã bỏ khớp, chờ khớp lại"}
        self.s.put(_pk(ct), f"GD#{gd_id}", gd)
        self.s.delete(_pk(ct), f"XULY#{gd_id}")
        return gd

    def huy_thu_hoa_don(self, ct: str, ma_hd: str) -> dict:
        """Đưa hóa đơn về trạng thái chưa thu: bỏ các khoản ghi tay, bỏ khớp các giao dịch đã khớp vào nó."""
        f = self.tra_hoa_don_theo_ma(ma_hd)
        if f is None or f[0] != ct:
            raise LoiNghiepVu(f"Không tìm thấy hóa đơn {ma_hd}")
        khoan = self.cac_khoan_da_thu(f[1])
        if not khoan:
            raise LoiNghiepVu(f"Hóa đơn {ma_hd} chưa ghi thu khoản nào")
        if khoan.get(None):
            self._tru_thu(ct, f[1], khoan[None], None)
        for gd_id in [k for k in khoan if k]:
            self.bo_khop_giao_dich(ct, gd_id)
        return self.tra_hoa_don_theo_ma(ma_hd)[1]

    def de_xuat_huy_thu(self, ct: str, ma, ky: str | None = None) -> dict:
        """Chủ trọ báo phòng CHƯA trả mà hệ thống ghi đã thu. Bản nháp chờ duyệt; bỏ trống ky = hóa đơn gần nhất có ghi thu."""
        r = self.phong(ct, ma)
        if ky is not None and not K.hop_le(ky):
            raise LoiNghiepVu("Kỳ phải có dạng YYYY-MM")
        # Không nói tháng → CHỈ hóa đơn gần nhất của phòng ("P2 chưa trả" là nói kỳ đang thu, không phải tháng cũ đã trả)
        hds = sorted((h for h in self.hoa_dons(ct, ky) if h["phong"] == r["ma"]),
                     key=lambda h: (h["ky"], h.get("tao_luc", "")), reverse=True)
        if not hds:
            raise LoiNghiepVu(f"{r['ma']} không có hóa đơn nào{' ' + K.ten_ky(ky).lower() if ky else ''}")
        co_thu = [h for h in hds if self.cac_khoan_da_thu(h)]
        if not co_thu or (not ky and co_thu[0] is not hds[0]):
            ten0 = hds[0].get("mo_ta") if hds[0].get("rieng") else K.ten_ky(hds[0]["ky"]).lower()
            raise LoiNghiepVu(f"Hóa đơn {ten0} của {r['ma']} đang ghi chưa thu đồng nào, không có gì để hủy. "
                              "Nếu ý là tháng khác thì hỏi chủ trọ tháng nào")
        hd = co_thu[0]
        khoan = self.cac_khoan_da_thu(hd)
        tong = sum(khoan.values())
        ten = hd.get("mo_ta") if hd.get("rieng") else K.ten_ky(hd["ky"]).lower()
        canh_bao = []
        ck = {k: v for k, v in khoan.items() if k}
        if ck:
            gds = [self.s.get(_pk(ct), f"GD#{g}") or {} for g in ck]
            nd = "; ".join(f"{vnd(g.get('so_tien', 0))} \"{g.get('noi_dung', '')}\"" for g in gds)
            canh_bao.append({"ma": "TIEN_CHUYEN_KHOAN", "muc": "canh_bao", "thong_diep":
                             f"Trong đó {vnd(sum(ck.values()))} là tiền CHUYỂN KHOẢN đã về tài khoản ({nd}). "
                             "Hủy thì giao dịch quay về Chưa khớp ở trang Tiền về để khớp lại, không bị xóa."})
        return self.tao_nhap(
            ct, "huy_thu", {"ma": r["ma"], "ma_hd": hd["ma_hd"], "ky": hd["ky"], "so_tien": tong},
            f"Hủy ghi thu {r['ma']} {ten}: bỏ {vnd(tong)} đang ghi đã thu, hóa đơn trở lại chưa thu",
            canh_bao,
        )

    def _ap_huy_thu(self, ct: str, p: dict) -> str:
        hd = self.huy_thu_hoa_don(ct, p["ma_hd"])
        return f"Đã hủy ghi thu hóa đơn {p['ma_hd']} của {p['ma']}, còn phải thu {vnd(hd['tong'] - hd['da_thu'])}"

    # ---------- tra cứu (đọc, không cần duyệt) ----------

    def cong_no(self, ct: str, ky: str | None = None) -> dict:
        ds = [
            {"phong": h["phong"], "ky": h["ky"], "ten": h.get("ten_nguoi_thue"), "tong": h["tong"],
             "da_thu": h["da_thu"], "con_no": h["tong"] - h["da_thu"], "ma_hd": h["ma_hd"]}
            for h in self.hoa_dons(ct, ky)
            if h["tong"] - h["da_thu"] > 0
        ]
        return {"so_phong_no": len(ds), "tong_no": sum(x["con_no"] for x in ds), "chi_tiet": ds}

    def doanh_thu(self, ct: str, tu_ky: str, den_ky: str) -> dict:
        if not (K.hop_le(tu_ky) and K.hop_le(den_ky)):
            raise LoiNghiepVu("Kỳ phải có dạng YYYY-MM")
        hds = [h for h in self.hoa_dons(ct) if tu_ky <= h["ky"] <= den_ky]
        theo_ky: dict[str, dict] = {}
        for h in hds:
            t = theo_ky.setdefault(h["ky"], {"ky": h["ky"], "phai_thu": 0, "da_thu": 0})
            t["phai_thu"] += h["tong"]
            t["da_thu"] += h["da_thu"]
        return {
            "tu_ky": tu_ky, "den_ky": den_ky,
            "tong_phai_thu": sum(t["phai_thu"] for t in theo_ky.values()),
            "tong_da_thu": sum(t["da_thu"] for t in theo_ky.values()),
            "theo_ky": sorted(theo_ky.values(), key=lambda t: t["ky"]),
        }

    # ---------- giao dịch tiền về ----------

    def giao_dichs(self, ct: str) -> list[dict]:
        return sorted(self.s.query(_pk(ct), "GD#"), key=lambda g: g["thoi_gian"], reverse=True)

    def xu_ly_giao_dich(self, ct: str, gd: dict) -> dict:
        """
        Ghi nhận tiền về. Khớp bằng CODE trước: tìm mã hóa đơn trong nội dung chuyển khoản.
        Trả về giao dịch đã lưu; trang_thai = 'da_khop' | 'chua_khop' (chủ trọ khớp tay hoặc bỏ qua).
        """
        gd = {**gd, "trang_thai": "chua_khop", "hoa_don": [], "phan_bo": [], "ghi_chu": ""}
        if not self.s.put_if_absent(_pk(ct), f"GD#{gd['id']}", gd):
            return {**self.s.get(_pk(ct), f"GD#{gd['id']}"), "trung": True}

        hds = []
        for ma in billing.tim_ma_trong_noi_dung(gd["noi_dung"]):
            f = self.tra_hoa_don_theo_ma(ma)
            if f and f[0] == ct:  # mã của nhà trọ khác: bỏ qua, không ghi thu chéo
                hds.append(f[1])
        if hds:
            gd = self._ghi_phan_bo(ct, gd, hds, "ma_hoa_don")
        self.s.put(_pk(ct), f"GD#{gd['id']}", gd)
        return gd

    def _ghi_phan_bo(self, ct: str, gd: dict, hds: list[dict], khop_boi: str) -> dict:
        """Chia tiền giao dịch cho các hóa đơn (kỳ cũ trước) bằng billing.phan_bo_tien rồi ghi thu."""
        hds = sorted(hds, key=lambda h: (h["ky"], h["phong"]))
        kq = billing.chia_tien_ve(int(gd["so_tien"]), [(h["ma_hd"], int(h["tong"]), int(h["da_thu"])) for h in hds])
        if not kq.phan_bo:
            ghi_chu = (f"Hóa đơn {', '.join(h['ma_hd'] for h in hds)} đã thu đủ trước đó" if kq.tong_no == 0
                       else f"Giao dịch {vnd(gd['so_tien'])}, không ghi thu")
            return {**gd, "ghi_chu": ghi_chu}
        self._giu_cho(ct, gd["id"])
        for ma_hd, so_tien in kq.phan_bo:
            self.ghi_thu(ct, ma_hd, so_tien, gd_id=gd["id"])
        ghi_chu = f"Trả thiếu {vnd(kq.thieu)}" if kq.thieu else (f"Trả thừa {vnd(kq.du)}" if kq.du else "")
        return {**gd, "trang_thai": "da_khop", "khop_boi": khop_boi, "ghi_chu": ghi_chu,
                "hoa_don": [m for m, _ in kq.phan_bo], "phan_bo": [{"ma_hd": m, "so_tien": s} for m, s in kq.phan_bo]}

    def _giu_cho(self, ct: str, gd_id: str) -> None:
        """
        Giữ chỗ giao dịch TRƯỚC khi ghi thu (ghi có điều kiện, chỉ một lần). Hai yêu cầu chạy cùng lúc, hoặc
        bấm lại sau khi lần trước chết giữa chừng (đã ghi thu nhưng chưa kịp lưu trạng thái) → không ghi thu lần hai.
        """
        if not self.s.put_if_absent(_pk(ct), f"XULY#{gd_id}", {"luc": self.now().isoformat()}):
            raise LoiNghiepVu("Giao dịch này đã được xử lý")

    def _gd_chua_khop(self, ct: str, gd_id: str) -> dict:
        gd = self.s.get(_pk(ct), f"GD#{gd_id}")
        if gd is None:
            raise LoiNghiepVu("Không tìm thấy giao dịch")
        if gd["trang_thai"] != "chua_khop" or self.s.get(_pk(ct), f"XULY#{gd_id}") is not None:
            raise LoiNghiepVu("Giao dịch này đã được xử lý")
        return gd

    def khop_tay(self, ct: str, gd_id: str, ma_hds: list[str]) -> dict:
        """Chủ trọ tự chọn hóa đơn cho giao dịch không có mã. Cùng cách chia tiền với khớp tự động."""
        gd = self._gd_chua_khop(ct, gd_id)
        if not ma_hds:
            raise LoiNghiepVu("Chọn ít nhất một hóa đơn")
        hds = []
        for ma in dict.fromkeys(str(m).strip().upper() for m in ma_hds):
            f = self.tra_hoa_don_theo_ma(ma)
            if f is None or f[0] != ct:
                raise LoiNghiepVu(f"Không tìm thấy hóa đơn {ma}")
            hds.append(f[1])
        gd = self._ghi_phan_bo(ct, gd, hds, "chu_tro")
        if gd["trang_thai"] != "da_khop":
            raise LoiNghiepVu("Các hóa đơn đã chọn không còn nợ")
        self.s.put(_pk(ct), f"GD#{gd['id']}", gd)
        return gd

    def bo_qua_giao_dich(self, ct: str, gd_id: str) -> dict:
        """Chủ trọ đánh dấu khoản tiền không phải tiền phòng."""
        gd = {**self._gd_chua_khop(ct, gd_id), "trang_thai": "bo_qua"}
        self._giu_cho(ct, gd_id)
        self.s.put(_pk(ct), f"GD#{gd['id']}", gd)
        return gd

def _trang_thai(tong: int, da_thu: int) -> str:
    if da_thu <= 0:
        return "chua_thu"
    return "da_thu" if da_thu >= tong else "thu_mot_phan"

"""
Lambda handler (Function URL, payload v2). CORS do Function URL cấu hình, không xử lý ở đây.

Endpoint:
  POST /api/dang-ky | /api/dang-nhap   tài khoản (tài khoản thử nghiệm do đội tạo bằng scripts/tai_khoan_thu.py)
  GET  /api/state                      toàn bộ dữ liệu cho giao diện chủ trọ
  POST /api/chat                       {text, anh: [s3 key]} → agent
  POST /api/phong/{ma}/tra-phong       chủ trọ bấm trả phòng (xóa thông tin người thuê)
  POST /api/chi-so                     {phong, loai, gia_tri, dau?} chủ trọ tự gõ chỉ số (không qua AI)
  GET  /api/phien | /api/phien/{id}    danh sách / nội dung các cuộc trò chuyện
  POST /api/phien/{id}/xoa             xóa một cuộc trò chuyện (dữ liệu nhà trọ giữ nguyên)
  POST /api/upload-url                 {content_type} → presigned PUT
  GET  /api/anh?key=                   presigned GET để xem ảnh
  POST /api/nhap/{id}/duyet | /huy     duyệt / hủy bản nháp
  POST /api/hoa-don/{ma_hd}/thu        {so_tien} ghi thu tay
  POST /api/ngan-hang                  cấu hình tài khoản nhận tiền (cho VietQR + SePay)
  POST /api/giao-dich/{id}/khop        {ma_hd: [..]} chủ trọ khớp tay giao dịch không có mã
  POST /api/giao-dich/{id}/bo-qua      đánh dấu không phải tiền phòng
  POST /api/gia-lap/tien-ve            {kieu: dung_ma|thieu|gop|khong_ma, phong?} giả lập SePay (chỉ tài khoản thử nghiệm)
  GET  /api/chi-phi                    chi phí AI ước tính
  GET  /api/public/hoa-don?t=          trang người thuê
  POST /webhooks/sepay                 webhook SePay (header Authorization: Apikey <key>)
"""

from __future__ import annotations

import base64
import hmac
import json
import re
import traceback
import uuid
from typing import Any, Callable

from . import auth, config, files, ngu_canh, payments, phien
from .agent import Agent, doc_anh_co_cache
from .ai import AI, HetLuot, HetNganSach
from .ngan_hang import danh_sach as danh_sach_ngan_hang
from .seed import tao_giao_dich_gia_lap
from .service import LoiNghiepVu, Service
from .store import DynamoStore, MemoryStore, Store


class HttpLoi(Exception):
    def __init__(self, status: int, msg: str) -> None:
        super().__init__(msg)
        self.status = status


class App:
    def __init__(self, store: Store, ai: AI, files_mod: Any = files) -> None:
        self.store = store
        self.svc = Service(store)
        self.ai = ai
        self.files = files_mod
        self._doc_anh = doc_anh_co_cache(store, ai, files_mod)
        self.agent = Agent(self.svc, ai, doc_anh=self._doc_anh)
        self.goi_agentcore = goi_agentcore  # thay được trong test
        self.routes: list[tuple[str, re.Pattern, Callable, bool]] = []
        r = self._route
        r("POST", r"/api/dang-ky", self.dang_ky, False)
        r("POST", r"/api/dang-nhap", self.dang_nhap, False)
        r("POST", r"/api/quen-mat-khau", self.quen_mat_khau, False)
        r("POST", r"/api/doi-mat-khau", self.doi_mat_khau, True)
        r("POST", r"/api/ma-khoi-phuc", self.ma_khoi_phuc, True)
        r("GET", r"/api/state", self.state, True)
        r("POST", r"/api/chat", self.chat, True)
        r("POST", r"/api/upload-url", self.upload_url, True)
        r("GET", r"/api/anh", self.xem_anh, True)
        r("POST", r"/api/chi-so", self.go_chi_so, True)
        r("POST", r"/api/phong/(?P<ma>P\d{1,4})/tra-phong", self.tra_phong, True)
        r("GET", r"/api/phien", self.ds_phien, True)
        r("GET", r"/api/so-thu", self.so_thu, True)
        r("GET", r"/api/phien/(?P<id>[a-f0-9]{12})", self.doc_phien, True)
        r("POST", r"/api/phien/(?P<id>[a-f0-9]{12})/xoa", self.xoa_phien, True)
        r("POST", r"/api/nhap/(?P<id>[a-f0-9]+)/duyet", self.duyet, True)
        r("POST", r"/api/nhap/(?P<id>[a-f0-9]+)/huy", self.huy, True)
        r("POST", r"/api/hoa-don/(?P<ma>TR[A-Z0-9]+)/thu", self.thu_tay, True)
        r("POST", r"/api/hoa-don/(?P<ma>TR[A-Z0-9]+)/huy-thu", self.huy_thu, True)
        r("POST", r"/api/ngan-hang", self.ngan_hang, True)
        r("POST", r"/api/chu-tro", self.chu_tro, True)
        r("POST", r"/api/hop-dong/(?P<id>[a-f0-9]+)/xoa", self.xoa_hop_dong, True)
        r("POST", r"/api/giao-dich/(?P<id>[A-Za-z0-9-]+)/khop", self.khop_giao_dich, True)
        r("POST", r"/api/giao-dich/(?P<id>[A-Za-z0-9-]+)/bo-qua", self.bo_qua_giao_dich, True)
        r("POST", r"/api/gia-lap/tien-ve", self.gia_lap_tien_ve, True)
        r("GET", r"/api/chi-phi", self.chi_phi, True)
        r("GET", r"/api/public/hoa-don", self.public_hoa_don, False)
        r("POST", r"/webhooks/sepay", self.sepay, False)
        r("POST", r"/api/public/bien-lai/upload-url", self.public_bien_lai_url, False)
        r("POST", r"/api/public/bien-lai", self.public_bien_lai, False)

    def _route(self, method, pattern, fn, can_dang_nhap):
        self.routes.append((method, re.compile(f"^{pattern}$"), fn, can_dang_nhap))

    # ---------- dispatch ----------

    def handle(self, event: dict) -> dict:
        try:
            method = event.get("requestContext", {}).get("http", {}).get("method", "GET")
            path = event.get("rawPath", "/")
            headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
            body_raw = event.get("body") or ""
            if event.get("isBase64Encoded"):
                body_raw = base64.b64decode(body_raw).decode()
            body = json.loads(body_raw) if body_raw else {}
            req = {"q": event.get("queryStringParameters") or {}, "body": body, "headers": headers}
            for m, pat, fn, can in self.routes:
                mt = pat.match(path)
                if m == method and mt:
                    if can:
                        tok = headers.get("authorization", "").removeprefix("Bearer ").strip()
                        req["ct"] = auth.doc_token(tok)
                        if not req["ct"]:
                            raise HttpLoi(401, "Phiên đăng nhập hết hạn, vui lòng đăng nhập lại")
                        # đã đổi / đặt lại mật khẩu sau khi phiên này đăng nhập → phiên cũ hết hiệu lực
                        doi_luc = (self.store.get(f"CT#{req['ct']}", "PROFILE") or {}).get("mk_doi_luc")
                        if doi_luc and auth.luc_cap_token(tok) < int(doi_luc):
                            raise HttpLoi(401, "Mật khẩu đã được đổi, vui lòng đăng nhập lại")
                    with self.svc.phien():  # đọc chỉ số 1 lần cho cả yêu cầu
                        return _resp(200, fn(req, **mt.groupdict()))
            raise HttpLoi(404, "Không tìm thấy")
        except HttpLoi as e:
            return _resp(e.status, {"loi": str(e)})
        except LoiNghiepVu as e:
            return _resp(400, {"loi": str(e)})
        except (HetNganSach, HetLuot) as e:
            return _resp(429, {"loi": str(e)})
        except (json.JSONDecodeError, KeyError, ValueError, TypeError) as e:
            return _resp(400, {"loi": f"Yêu cầu không hợp lệ: {e}"})
        except Exception:
            traceback.print_exc()
            return _resp(500, {"loi": "Lỗi hệ thống, vui lòng thử lại"})

    # ---------- tài khoản ----------

    def dang_ky(self, req):
        b = req["body"]
        ct = self.svc.tao_tai_khoan(b["ten_dang_nhap"], b["mat_khau"], b.get("ten_nha_tro") or "Nhà trọ của tôi")
        # mã khôi phục hiện MỘT lần ngay sau khi đăng ký (quên mật khẩu thì dùng mã này)
        return {"token": auth.tao_token(ct), "ct": ct, "ma_khoi_phuc": self.svc.tao_ma_khoi_phuc(b["ten_dang_nhap"])}

    def quen_mat_khau(self, req):
        b = req["body"]
        ct, ma_moi = self.svc.khoi_phuc_mat_khau(b.get("ten_dang_nhap"), b.get("ma_khoi_phuc"), b.get("mat_khau_moi"))
        return {"token": auth.tao_token(ct, auth.TTL_TOKEN + 1), "ct": ct, "ma_khoi_phuc": ma_moi}

    def doi_mat_khau(self, req):
        b = req["body"]
        self.svc.doi_mat_khau(req["ct"], b.get("ten_dang_nhap"), b.get("mat_khau_cu"), b.get("mat_khau_moi"))
        # máy đang dùng nhận token mới (tính từ mốc đổi mật khẩu); các máy khác phải đăng nhập lại
        return {"token": auth.tao_token(req["ct"], auth.TTL_TOKEN + 1)}

    def ma_khoi_phuc(self, req):
        b = req["body"]
        return {"ma_khoi_phuc": self.svc.cap_lai_ma_khoi_phuc(req["ct"], b.get("ten_dang_nhap"), b.get("mat_khau"))}

    def dang_nhap(self, req):
        b = req["body"]
        rec = self.svc.tai_khoan(b["ten_dang_nhap"])
        if not rec or not auth.kiem_tra_mat_khau(str(b["mat_khau"]), rec["mk"]):
            raise HttpLoi(401, "Sai tên đăng nhập hoặc mật khẩu")
        return {"token": auth.tao_token(rec["ct"]), "ct": rec["ct"]}

    # ---------- chủ trọ ----------

    def state(self, req):
        ct, svc = req["ct"], self.svc
        ky = svc.ky_hien_tai()
        prof = svc.profile(ct)
        return {
            "ky_hien_tai": ky,
            "nha_tro": {"ten": prof.get("ten"), "thu_nghiem": bool(prof.get("thu_nghiem")), "kich_ban": prof.get("kich_ban"),
                        "ngan_hang": prof.get("ngan_hang"), "bang_gia": prof.get("bang_gia"),
                        "chu_tro": prof.get("chu_tro"), "ten_dang_nhap": prof.get("ten_dang_nhap")},
            "phong": [
                {**r, "chi_so": {l: svc.chi_so(ct, ky, r["ma"], l) for l in ("dien", "nuoc")},
                 # null = chưa có mốc (phòng mới chưa nhập chỉ số đầu), KHÔNG phải 0
                 "chi_so_truoc": {l: svc.moc_truoc(ct, ky, r["ma"], l) for l in ("dien", "nuoc")},
                 "du_kien": ngu_canh.du_kien_hoa_don(svc, ct, ky, r["ma"])}
                for r in svc.phongs(ct)
            ],
            "ban_nhap": svc.nhaps(ct),
            "hoa_don": sorted(svc.hoa_dons(ct), key=lambda h: (h["ky"], int(h["phong"][1:])), reverse=True),
            "giao_dich": svc.giao_dichs(ct)[:30],
            "hop_dong": svc.hop_dongs(ct),
            "link_hoa_don_goc": f"{config.PUBLIC_WEB_URL}/hoa-don?t=",
            "ds_ngan_hang": danh_sach_ngan_hang(),
        }

    def chat(self, req):
        b = req["body"]
        keys = [str(k) for k in (b.get("anh") or [])][:6]
        for k in keys:
            if not k.startswith(f"{req['ct']}/"):
                raise HttpLoi(403, "Ảnh không thuộc nhà trọ này")
        text = str(b.get("text") or "")[:1000]
        ph = str(b.get("phien") or "") or None
        if ph and not phien.hop_le(ph):
            raise HttpLoi(400, "Mã cuộc trò chuyện không hợp lệ")
        if config.AGENT_RUNTIME_ARN:
            try:
                kq = self.goi_agentcore(req["ct"], text, keys, ph)
            except Exception:
                traceback.print_exc()  # AgentCore lỗi → vẫn phục vụ được bằng agent trong Lambda
                kq = None
            if kq is not None:
                if not kq.get("ok"):
                    raise HttpLoi(int(kq.get("status", 500)), kq.get("loi", "Lỗi agent"))
                kq.pop("ok", None)
                return kq
        return {**self.agent.chay(req["ct"], text, keys, ph), "chay_tren": "lambda"}

    # ---------- phiên trò chuyện ----------

    def ds_phien(self, req):
        return {"phien": phien.danh_sach(self.store, req["ct"])}

    def so_thu(self, req):
        """Sổ thu: mọi khoản tiền đã nhận trong khoảng ngày (?tu=YYYY-MM-DD&den=YYYY-MM-DD)."""
        q = req["q"]
        for k in ("tu", "den"):
            if q.get(k) and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(q[k])):
                raise HttpLoi(400, "Ngày phải có dạng YYYY-MM-DD")
        return {"thu": self.svc.so_thu(req["ct"], q.get("tu"), q.get("den"))}

    def doc_phien(self, req, id):
        p = phien.doc(self.store, req["ct"], id)
        if p is None:
            raise HttpLoi(404, "Không tìm thấy cuộc trò chuyện")
        return {"id": p["id"], "tieu_de": p["tieu_de"],
                "tin": [{**{k: t[k] for k in ("role", "text", "qr", "anh") if k in t},
                         # bản nháp hợp đồng của lượt đó: khung chat hiện thẻ "Xem hợp đồng"
                         **({"hop_dong": hd} if (hd := [n["id"] for n in t.get("nhap") or [] if n.get("loai") == "hop_dong"]) else {}),
                         # bản nháp của lượt đó + trạng thái hiện tại: khung chat cho duyệt ngay trong tin
                         **({"nhap": [{**n, "trang_thai": self._trang_thai_nhap(req["ct"], n["id"])} for n in t["nhap"]]}
                            if t.get("nhap") else {})}
                        for t in p["tin"]]}

    def _trang_thai_nhap(self, ct: str, id: str) -> str:
        if self.store.get(f"CT#{ct}", f"NHAP#{id}") is not None:
            return "cho"
        return "da_duyet" if self.store.get(f"CT#{ct}", f"DUYET#{id}") is not None else "da_bo"

    def xoa_phien(self, req, id):
        """Xóa một cuộc trò chuyện (phòng, chỉ số, hóa đơn, bản nháp giữ nguyên)."""
        phien.xoa(self.store, req["ct"], id)
        return {"ok": True}

    def upload_url(self, req):
        ct_type = str(req["body"].get("content_type") or "image/jpeg")
        key = self.files.tao_key(req["ct"], "anh", ct_type)
        return {"key": key, "url": self.files.link_tai_len(key, ct_type)}

    def xem_anh(self, req):
        key = str(req["q"].get("key") or "")
        if not key.startswith(f"{req['ct']}/"):
            raise HttpLoi(403, "Ảnh không thuộc nhà trọ này")
        return {"url": self.files.link_xem(key)}

    def go_chi_so(self, req):
        """
        Chủ trọ TỰ GÕ chỉ số ở trang Chốt số: không qua AI (AI có thể hiểu nhầm số/kỳ và tốn tiền).
        Vẫn qua đủ kiểm tra của service. Không có cảnh báo → áp dụng luôn; có cảnh báo → để bản nháp cho chủ trọ xem.
        b = {phong, loai: dien|nuoc, gia_tri, dau?: true = chỉ số đầu (lúc bắt đầu dùng hệ thống)}
        """
        b, ct, svc = req["body"], req["ct"], self.svc
        loai = str(b.get("loai"))
        if loai not in ("dien", "nuoc"):
            raise LoiNghiepVu("Loại chỉ số phải là điện hoặc nước")
        gia_tri = int(b["gia_tri"])
        if b.get("dau"):
            d = svc.de_xuat_cap_nhat_phong(ct, b["phong"], {f"chi_so_dau_{loai}": gia_tri})
        else:
            d = svc.de_xuat_chi_so(ct, b["phong"], loai, gia_tri)
        if d["canh_bao"]:
            return {"da_ghi": False, "ban_nhap": d,
                    "thong_bao": "Số này có điểm cần xem lại, đã để ở Chờ duyệt: " + "; ".join(c["thong_diep"] for c in d["canh_bao"])}
        kq = svc.duyet_nhap(ct, d["id"])
        return {"da_ghi": True, "thong_bao": f"{d['mo_ta']}. {kq['ket_qua']}."}

    def tra_phong(self, req, ma):
        """Chủ trọ tự bấm "Trả phòng" (không qua AI). Chỉ khi đã trả đủ tiền: xóa người thuê và hóa đơn, giữ chỉ số."""
        d = self.svc.de_xuat_cap_nhat_phong(req["ct"], ma, {"tra_phong": True})
        kq = self.svc.duyet_nhap(req["ct"], d["id"])
        return {"ok": True, "thong_bao": kq["ket_qua"], "canh_bao": [c["thong_diep"] for c in d["canh_bao"]]}

    def duyet(self, req, id):
        kq = self.svc.duyet_nhap(req["ct"], id)
        phien.gan_qr(self.store, req["ct"], id, kq.get("hoa_don") or [])
        return kq

    def huy(self, req, id):
        self.svc.huy_nhap(req["ct"], id)
        return {"ok": True}

    def huy_thu(self, req, ma):
        """Chủ trọ tự bấm trên trang hóa đơn (không qua AI): đưa hóa đơn về chưa thu."""
        return {"hoa_don": self.svc.huy_thu_hoa_don(req["ct"], ma)}

    def thu_tay(self, req, ma):
        hd = self.svc.ghi_thu(req["ct"], ma, int(req["body"]["so_tien"]), nguon="tien_mat")
        return {"hoa_don": hd}

    def chu_tro(self, req):
        """Thông tin chủ trọ in lên hợp đồng (chủ trọ tự nhập, không qua AI)."""
        return {"chu_tro": self.svc.cai_chu_tro(req["ct"], req["body"] or {})}

    def xoa_hop_dong(self, req, id):
        self.svc.xoa_hop_dong(req["ct"], id)
        return {"ok": True}

    def ngan_hang(self, req):
        b = req["body"]
        self.svc.cai_ngan_hang(req["ct"], b["bin"], b.get("ten_ngan_hang", ""), b["so_tk"], b["ten_tk"])
        return {"ok": True}

    def khop_giao_dich(self, req, id):
        ma_hds = req["body"].get("ma_hd") or []
        if not isinstance(ma_hds, list):
            raise LoiNghiepVu("ma_hd phải là danh sách mã hóa đơn")
        return {"giao_dich": self.svc.khop_tay(req["ct"], id, [str(m) for m in ma_hds])}

    def bo_qua_giao_dich(self, req, id):
        return {"giao_dich": self.svc.bo_qua_giao_dich(req["ct"], id)}

    def gia_lap_tien_ve(self, req):
        ct, svc = req["ct"], self.svc
        if not svc.profile(ct).get("thu_nghiem"):
            raise HttpLoi(403, "Chỉ tài khoản thử nghiệm mới giả lập được tiền về")
        gd = tao_giao_dich_gia_lap(svc, ct, req["body"].get("kieu", "dung_ma"), req["body"].get("phong"))
        return payments.nhan_tien(svc, ct, gd)

    def chi_phi(self, req):
        return self.ai.tong_chi_phi()

    # ---------- người thuê (công khai) ----------

    def _hd_theo_token(self, t) -> tuple[str, dict]:
        f = self.svc.tra_hoa_don_theo_token(str(t or ""))
        if f is None:
            raise HttpLoi(404, "Không tìm thấy hóa đơn")
        return f

    def public_bien_lai_url(self, req):
        """Người thuê lấy link tải ảnh biên lai lên (theo token của link hóa đơn, không cần đăng nhập)."""
        ct, hd = self._hd_theo_token(req["body"].get("t"))
        self.svc.kiem_tra_gui_bien_lai(ct, hd)
        ct_type = str(req["body"].get("content_type") or "image/jpeg")
        key = self.files.tao_key(ct, "bien-lai", ct_type)
        return {"key": key, "url": self.files.link_tai_len(key, ct_type)}

    def public_bien_lai(self, req):
        """Người thuê bấm "đã chuyển khoản": AI đọc biên lai, code đối chiếu, tạo bản nháp cho chủ trọ duyệt."""
        b = req["body"]
        ct, hd = self._hd_theo_token(b.get("t"))
        key = str(b.get("key") or "")
        if not key.startswith(f"{ct}/bien-lai/"):
            raise HttpLoi(403, "Ảnh không hợp lệ")
        self.svc.kiem_tra_gui_bien_lai(ct, hd)
        doc = None
        try:
            data, fmt = self.files.doc_bytes(key)
            doc = self.ai.doc_bien_lai(ct, data, fmt)
        except Exception as e:  # đọc lỗi / hết lượt: vẫn báo chủ trọ, kèm ảnh để tự xem
            print(f"doc_bien_lai lỗi: {type(e).__name__}: {e}")
        self.svc.bao_chuyen_khoan(ct, hd["ma_hd"], key, doc)
        return {"ok": True}

    def public_hoa_don(self, req):
        ct, hd = self._hd_theo_token(req["q"].get("t"))
        prof = self.svc.profile(ct)
        nh = prof.get("ngan_hang") or {}
        con_lai = hd["tong"] - hd["da_thu"]
        return {
            "nha_tro": prof.get("ten"), "thu_nghiem": _du_lieu_gia(prof),
            "hoa_don": {**{k: hd[k] for k in ("ma_hd", "ky", "phong", "ten_nguoi_thue", "dong", "tong", "da_thu", "trang_thai")},
                        **({"rieng": True, "mo_ta": hd.get("mo_ta")} if hd.get("rieng") else {}),
                        **({"bien_lai_cho": True} if hd.get("bien_lai_cho") else {})},
            "con_lai": con_lai,
            "thanh_toan": {
                "ngan_hang": nh.get("ten_ngan_hang"), "bin": nh.get("bin"), "so_tk": nh.get("so_tk"),
                "ten_tk": nh.get("ten_tk"), "so_tien": con_lai, "noi_dung": hd["ma_hd"],
            } if nh else None,
        }

    # ---------- SePay ----------

    def sepay(self, req):
        if not config.SEPAY_API_KEY:
            raise HttpLoi(503, "Chưa cấu hình SePay")
        # So sánh hằng thời gian (theo mẫu của SePay), không để đoán dần API key qua thời gian phản hồi
        if not hmac.compare_digest(req["headers"].get("authorization", ""), f"Apikey {config.SEPAY_API_KEY}"):
            raise HttpLoi(401, "Sai API key")
        # SePay chỉ tính là gửi thành công khi body ĐÚNG {"success": true} (thêm trường khác là thất bại, SePay gửi lại mãi).
        # Tiền ra, tài khoản không thuộc nhà trọ nào (vd payload "Gửi thử" của SePay): vẫn trả thành công, không ghi gì.
        gd = payments.tu_sepay(req["body"])
        if gd is None:
            return {"success": True}
        ref = self.store.get(f"ACCT#{gd['so_tk']}", "-")
        if ref is None:
            print(f"SePay: tài khoản {gd['so_tk'][-4:].rjust(len(gd['so_tk']), '*')} không thuộc nhà trọ nào, bỏ qua")
            return {"success": True}
        payments.nhan_tien(self.svc, ref["ct"], gd)
        return {"success": True}


def _du_lieu_gia(prof: dict) -> bool:
    """Nhà trọ chứa dữ liệu giả: tài khoản thử nghiệm, hoặc nhà trọ demo cũ (trước 29/11, còn phiên tối đa 14 ngày)."""
    return bool(prof.get("thu_nghiem") or prof.get("demo"))


def goi_agentcore(ct: str, text: str, anh: list[str], phien_id: str | None = None) -> dict:
    """Gọi agent trên AgentCore Runtime. Quyền gọi được cấp bằng resource policy trên runtime."""
    import boto3
    from botocore.config import Config

    # Đọc nhiều ảnh đồng hồ có thể mất ~30–60 giây; boto3 mặc định chỉ chờ 60 giây. Không tự gọi lại (tránh đọc 2 lần).
    client = boto3.client("bedrock-agentcore", region_name=config.REGION,
                          config=Config(read_timeout=110, connect_timeout=10, retries={"max_attempts": 1}))
    payload = {"ct": ct, "text": text, "anh": anh, "phien": phien_id, "cau_hinh": config.cau_hinh_gui_agent()}
    r = client.invoke_agent_runtime(
        agentRuntimeArn=config.AGENT_RUNTIME_ARN,
        runtimeSessionId=f"phongtro-{ct}-{uuid.uuid4().hex}",  # tối thiểu 33 ký tự
        payload=json.dumps(payload, ensure_ascii=False).encode(),
        contentType="application/json",
        accept="application/json",
    )
    body = r["response"].read() if hasattr(r["response"], "read") else r["response"]
    return json.loads(body)


def _resp(status: int, data: dict) -> dict:
    return {"statusCode": status, "headers": {"content-type": "application/json; charset=utf-8"},
            "body": json.dumps(data, ensure_ascii=False, default=str)}


_APP: App | None = None


def lambda_handler(event, context):
    global _APP
    if _APP is None:
        store = DynamoStore(config.TABLE_NAME) if config.TABLE_NAME else MemoryStore()
        _APP = App(store, AI(store))
    return _APP.handle(event)

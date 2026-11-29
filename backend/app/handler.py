"""
Lambda handler (Function URL, payload v2). CORS do Function URL cấu hình, không xử lý ở đây.

Endpoint:
  POST /api/demo/start                 tạo nhà trọ demo riêng → token
  POST /api/dang-ky | /api/dang-nhap   tài khoản thật
  GET  /api/state                      toàn bộ dữ liệu cho giao diện chủ trọ
  POST /api/chat                       {text, anh: [s3 key]} → agent
  POST /api/upload-url                 {content_type} → presigned PUT
  GET  /api/anh?key=                   presigned GET để xem ảnh
  POST /api/nhap/{id}/duyet | /huy     duyệt / hủy bản nháp
  POST /api/hoa-don/{ma_hd}/thu        {so_tien} ghi thu tay
  POST /api/ngan-hang                  cấu hình tài khoản nhận tiền (cho VietQR + SePay)
  POST /api/giao-dich/{id}/khop        {ma_hd: [..]} chủ trọ khớp tay giao dịch không có mã
  POST /api/giao-dich/{id}/bo-qua      đánh dấu không phải tiền phòng
  POST /api/demo/tien-ve               {kieu: dung_ma|thieu|gop|khong_ma, phong?} giả lập SePay (chỉ nhà trọ demo)
  GET  /api/chi-phi                    chi phí AI ước tính
  GET  /api/public/hoa-don?t=          trang người thuê
  POST /api/public/upload-url          {t, content_type}
  POST /api/public/bien-lai            {t, key}
  POST /webhooks/sepay                 webhook SePay (header Authorization: Apikey <key>)
"""

from __future__ import annotations

import base64
import json
import re
import traceback
import unicodedata
import uuid
from typing import Any, Callable

from . import auth, config, files, payments
from . import ky as K
from .agent import Agent, doc_anh_co_cache
from .ai import AI, HetLuot, HetNganSach
from .seed import tao_demo
from .service import LoiNghiepVu, Service, chuan_hoa_ma_phong
from .store import DynamoStore, MemoryStore, Store


class HttpLoi(Exception):
    def __init__(self, status: int, msg: str) -> None:
        super().__init__(msg)
        self.status = status


def _bo_dau(s: str) -> str:
    s = unicodedata.normalize("NFD", s).replace("đ", "d").replace("Đ", "D")
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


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
        r("POST", r"/api/demo/start", self.demo_start, False)
        r("POST", r"/api/dang-ky", self.dang_ky, False)
        r("POST", r"/api/dang-nhap", self.dang_nhap, False)
        r("GET", r"/api/state", self.state, True)
        r("POST", r"/api/chat", self.chat, True)
        r("POST", r"/api/upload-url", self.upload_url, True)
        r("GET", r"/api/anh", self.xem_anh, True)
        r("POST", r"/api/nhap/(?P<id>[a-f0-9]+)/duyet", self.duyet, True)
        r("POST", r"/api/nhap/(?P<id>[a-f0-9]+)/huy", self.huy, True)
        r("POST", r"/api/hoa-don/(?P<ma>TR[A-Z0-9]+)/thu", self.thu_tay, True)
        r("POST", r"/api/ngan-hang", self.ngan_hang, True)
        r("POST", r"/api/giao-dich/(?P<id>[A-Za-z0-9-]+)/khop", self.khop_giao_dich, True)
        r("POST", r"/api/giao-dich/(?P<id>[A-Za-z0-9-]+)/bo-qua", self.bo_qua_giao_dich, True)
        r("POST", r"/api/demo/tien-ve", self.demo_tien_ve, True)
        r("GET", r"/api/chi-phi", self.chi_phi, True)
        r("GET", r"/api/public/hoa-don", self.public_hoa_don, False)
        r("POST", r"/api/public/upload-url", self.public_upload_url, False)
        r("POST", r"/api/public/bien-lai", self.public_bien_lai, False)
        r("POST", r"/webhooks/sepay", self.sepay, False)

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

    def _tao_ct(self, ten: str, demo: bool) -> str:
        ct = uuid.uuid4().hex[:12]
        self.svc.luu_profile(ct, {"ct": ct, "ten": ten, "demo": demo, "ngan_hang": None, "bang_gia": None})
        return ct

    def demo_start(self, req):
        n = self.store.incr("DEMO", "COUNT", {"n": 1})["n"]
        if n > config.MAX_DEMO_ACCOUNTS:
            raise HttpLoi(429, "Đã đạt giới hạn số tài khoản dùng thử")
        ct = uuid.uuid4().hex[:12]
        tao_demo(self.svc, ct)
        return {"token": auth.tao_token(ct), "ct": ct}

    def dang_ky(self, req):
        b = req["body"]
        ten_dn = str(b["ten_dang_nhap"]).strip().lower()
        if not re.fullmatch(r"[a-z0-9_.]{3,30}", ten_dn) or len(str(b["mat_khau"])) < 8:
            raise LoiNghiepVu("Tên đăng nhập 3–30 ký tự (a-z, 0-9, _ .) và mật khẩu ít nhất 8 ký tự")
        ct = uuid.uuid4().hex[:12]
        if not self.store.put_if_absent(f"LOGIN#{ten_dn}", "-", {"ct": ct, "mk": auth.hash_mat_khau(str(b["mat_khau"]))}):
            raise LoiNghiepVu("Tên đăng nhập đã có người dùng")
        self.svc.luu_profile(ct, {"ct": ct, "ten": str(b.get("ten_nha_tro") or "Nhà trọ của tôi")[:80],
                                  "demo": False, "ngan_hang": None, "bang_gia": None})
        return {"token": auth.tao_token(ct), "ct": ct}

    def dang_nhap(self, req):
        b = req["body"]
        rec = self.store.get(f"LOGIN#{str(b['ten_dang_nhap']).strip().lower()}", "-")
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
            "nha_tro": {k: prof.get(k) for k in ("ten", "demo", "ngan_hang", "bang_gia")},
            "phong": [
                {**r, "chi_so": {l: svc.chi_so(ct, ky, r["ma"], l) for l in ("dien", "nuoc")},
                 "chi_so_truoc": {l: svc.chi_so_truoc(ct, ky, r["ma"], l) for l in ("dien", "nuoc")}}
                for r in svc.phongs(ct)
            ],
            "ban_nhap": svc.nhaps(ct),
            "hoa_don": sorted(svc.hoa_dons(ct), key=lambda h: (h["ky"], int(h["phong"][1:])), reverse=True),
            "giao_dich": svc.giao_dichs(ct)[:30],
            "bien_lai": svc.bien_lais(ct)[:30],
            "chat": (self.store.get(f"CT#{ct}", "CHAT") or {}).get("tin", []),
            "link_hoa_don_goc": f"{config.PUBLIC_WEB_URL}/hoa-don?t=",
        }

    def chat(self, req):
        b = req["body"]
        keys = [str(k) for k in (b.get("anh") or [])][:6]
        for k in keys:
            if not k.startswith(f"{req['ct']}/"):
                raise HttpLoi(403, "Ảnh không thuộc nhà trọ này")
        text = str(b.get("text") or "")[:1000]
        if config.AGENT_RUNTIME_ARN:
            try:
                kq = self.goi_agentcore(req["ct"], text, keys)
            except Exception:
                traceback.print_exc()  # AgentCore lỗi → vẫn phục vụ được bằng agent trong Lambda
                kq = None
            if kq is not None:
                if not kq.get("ok"):
                    raise HttpLoi(int(kq.get("status", 500)), kq.get("loi", "Lỗi agent"))
                kq.pop("ok", None)
                return kq
        return {**self.agent.chay(req["ct"], text, keys), "chay_tren": "lambda"}

    def upload_url(self, req):
        ct_type = str(req["body"].get("content_type") or "image/jpeg")
        key = self.files.tao_key(req["ct"], "anh", ct_type)
        return {"key": key, "url": self.files.link_tai_len(key, ct_type)}

    def xem_anh(self, req):
        key = str(req["q"].get("key") or "")
        if not key.startswith(f"{req['ct']}/"):
            raise HttpLoi(403, "Ảnh không thuộc nhà trọ này")
        return {"url": self.files.link_xem(key)}

    def duyet(self, req, id):
        return self.svc.duyet_nhap(req["ct"], id)

    def huy(self, req, id):
        self.svc.huy_nhap(req["ct"], id)
        return {"ok": True}

    def thu_tay(self, req, ma):
        hd = self.svc.ghi_thu(req["ct"], ma, int(req["body"]["so_tien"]))
        return {"hoa_don": hd}

    def ngan_hang(self, req):
        b, ct = req["body"], req["ct"]
        nh = {"bin": str(b["bin"]), "ten_ngan_hang": str(b.get("ten_ngan_hang", ""))[:40],
              "so_tk": re.sub(r"\D", "", str(b["so_tk"])), "ten_tk": str(b["ten_tk"]).upper()[:60]}
        if not nh["so_tk"] or not nh["bin"].isdigit():
            raise LoiNghiepVu("Số tài khoản hoặc mã ngân hàng không hợp lệ")
        prof = self.svc.profile(ct)
        if prof.get("demo"):
            raise LoiNghiepVu("Nhà trọ demo dùng tài khoản ngân hàng giả")
        prof["ngan_hang"] = nh
        self.svc.luu_profile(ct, prof)
        self.store.put(f"ACCT#{nh['so_tk']}", "-", {"ct": ct})
        return {"ok": True}

    def khop_giao_dich(self, req, id):
        ma_hds = req["body"].get("ma_hd") or []
        if not isinstance(ma_hds, list):
            raise LoiNghiepVu("ma_hd phải là danh sách mã hóa đơn")
        return {"giao_dich": self.svc.khop_tay(req["ct"], id, [str(m) for m in ma_hds])}

    def bo_qua_giao_dich(self, req, id):
        return {"giao_dich": self.svc.bo_qua_giao_dich(req["ct"], id)}

    def demo_tien_ve(self, req):
        ct, svc = req["ct"], self.svc
        if not svc.profile(ct).get("demo"):
            raise HttpLoi(403, "Chỉ nhà trọ demo mới giả lập được tiền về")
        kieu = req["body"].get("kieu", "dung_ma")
        if kieu not in ("dung_ma", "thieu", "gop", "khong_ma"):
            raise LoiNghiepVu("Kiểu giả lập không hợp lệ")
        no = svc.cong_no(ct)["chi_tiet"]
        if req["body"].get("phong"):
            ma_phong = chuan_hoa_ma_phong(req["body"]["phong"])
            no = [x for x in no if x["phong"] == ma_phong]
        if not no:
            raise LoiNghiepVu("Không còn hóa đơn nào đang nợ để giả lập. Hãy lập hóa đơn kỳ mới trước.")
        x = sorted(no, key=lambda x: (x["ky"], x["phong"]), reverse=True)[0]
        ten = _bo_dau(x["ten"] or "").upper()
        if kieu == "gop":
            theo_phong: dict[str, list[dict]] = {}
            for h in no:
                theo_phong.setdefault(h["phong"], []).append(h)
            nhieu = sorted((ds for ds in theo_phong.values() if len(ds) >= 2), key=lambda ds: ds[0]["phong"])
            if not nhieu:
                raise LoiNghiepVu("Chưa có phòng nào nợ từ 2 kỳ trở lên để giả lập trả gộp")
            ds = sorted(nhieu[0], key=lambda h: h["ky"])[:2]
            ten = _bo_dau(ds[0]["ten"] or "").upper()
            noi_dung, so_tien = f"{ds[0]['ma_hd']} {ds[1]['ma_hd']} {ten} chuyen khoan", ds[0]["con_no"] + ds[1]["con_no"]
        elif kieu == "khong_ma":
            noi_dung, so_tien = f"{ten} chuyen tien phong", x["con_no"]
        elif kieu == "thieu":
            noi_dung, so_tien = f"{x['ma_hd']} {ten} chuyen khoan", max(10_000, x["con_no"] - 200_000)
        else:
            noi_dung, so_tien = f"{x['ma_hd']} {ten} chuyen khoan", x["con_no"]
        gd = {"id": f"gialap-{uuid.uuid4().hex[:10]}", "nguon": "gia_lap", "ngan_hang": "MB Bank",
              "so_tk": "0000000000", "thoi_gian": K.now_vn().strftime("%Y-%m-%d %H:%M:%S"),
              "so_tien": so_tien, "noi_dung": noi_dung, "ma_tham_chieu": None}
        return payments.nhan_tien(svc, ct, gd)

    def chi_phi(self, req):
        return self.ai.tong_chi_phi()

    # ---------- người thuê (công khai) ----------

    def _hd_theo_token(self, t) -> tuple[str, dict]:
        f = self.svc.tra_hoa_don_theo_token(str(t or ""))
        if f is None:
            raise HttpLoi(404, "Không tìm thấy hóa đơn")
        return f

    def public_hoa_don(self, req):
        ct, hd = self._hd_theo_token(req["q"].get("t"))
        prof = self.svc.profile(ct)
        nh = prof.get("ngan_hang") or {}
        con_lai = hd["tong"] - hd["da_thu"]
        return {
            "nha_tro": prof.get("ten"), "demo": prof.get("demo", False),
            "hoa_don": {k: hd[k] for k in ("ma_hd", "ky", "phong", "ten_nguoi_thue", "dong", "tong", "da_thu", "trang_thai")},
            "con_lai": con_lai,
            "thanh_toan": {
                "ngan_hang": nh.get("ten_ngan_hang"), "bin": nh.get("bin"), "so_tk": nh.get("so_tk"),
                "ten_tk": nh.get("ten_tk"), "so_tien": con_lai, "noi_dung": hd["ma_hd"],
            } if nh else None,
        }

    def public_upload_url(self, req):
        ct, hd = self._hd_theo_token(req["body"].get("t"))
        ct_type = str(req["body"].get("content_type") or "image/jpeg")
        key = self.files.tao_key(ct, "bien-lai", ct_type)
        return {"key": key, "url": self.files.link_tai_len(key, ct_type)}

    def public_bien_lai(self, req):
        ct, hd = self._hd_theo_token(req["body"].get("t"))
        key = str(req["body"]["key"])
        if not key.startswith(f"{ct}/bien-lai/"):
            raise HttpLoi(403, "Ảnh không hợp lệ")
        doc = self._doc_anh(ct, key)
        bl = self.svc.ghi_bien_lai(ct, hd, key, doc)
        thong_bao = {
            "khop": "Đã xác nhận: chủ trọ đã nhận được khoản tiền này.",
            "chua_thay_tien_ve": "Đã gửi biên lai. Hệ thống chưa thấy tiền về, chủ trọ sẽ kiểm tra lại.",
            "khong_doc_duoc": "Không đọc được biên lai. Vui lòng chụp lại rõ hơn.",
        }[bl["ket_qua"]]
        return {"ket_qua": bl["ket_qua"], "thong_bao": thong_bao}

    # ---------- SePay ----------

    def sepay(self, req):
        if not config.SEPAY_API_KEY:
            raise HttpLoi(503, "Chưa cấu hình SePay")
        if req["headers"].get("authorization", "") != f"Apikey {config.SEPAY_API_KEY}":
            raise HttpLoi(401, "Sai API key")
        gd = payments.tu_sepay(req["body"])
        if gd is None:
            return {"success": True}
        ref = self.store.get(f"ACCT#{gd['so_tk']}", "-")
        if ref is None:
            return {"success": True, "ghi_chu": "Tài khoản không thuộc nhà trọ nào"}
        payments.nhan_tien(self.svc, ref["ct"], gd)
        return {"success": True}


def goi_agentcore(ct: str, text: str, anh: list[str]) -> dict:
    """Gọi agent trên AgentCore Runtime. Quyền gọi được cấp bằng resource policy trên runtime."""
    import boto3
    from botocore.config import Config

    # Đọc nhiều ảnh đồng hồ có thể mất ~30–60 giây; boto3 mặc định chỉ chờ 60 giây. Không tự gọi lại (tránh đọc 2 lần).
    client = boto3.client("bedrock-agentcore", region_name=config.REGION,
                          config=Config(read_timeout=110, connect_timeout=10, retries={"max_attempts": 1}))
    payload = {
        "ct": ct, "text": text, "anh": anh,
        "cau_hinh": {
            "TABLE_NAME": config.TABLE_NAME, "BUCKET_NAME": config.BUCKET_NAME,
            "MODEL_CHAT": config.MODEL_CHAT, "MODEL_VISION": config.MODEL_VISION,
            "MODEL_VISION_2": config.MODEL_VISION_2, "MODEL_DINH_VI": config.MODEL_DINH_VI,
            # Gửi nội bộ (chỉ role Lambda gọi được runtime); runtime không có biến môi trường riêng
            "DEEPSEEK_API_KEY": config.DEEPSEEK_API_KEY, "DEEPSEEK_BUDGET_USD": config.DEEPSEEK_BUDGET_USD,
            "PUBLIC_WEB_URL": config.PUBLIC_WEB_URL, "BUDGET_USD": config.BUDGET_USD,
            "QUOTA_AI_CALLS_PER_DAY": config.QUOTA_AI_CALLS_PER_DAY,
        },
    }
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

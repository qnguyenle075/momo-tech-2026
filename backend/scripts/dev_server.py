"""
Server chạy LOCAL để làm frontend mà không cần AWS (máy local không gọi được Nova).
- Dữ liệu trong bộ nhớ (mất khi tắt).
- "AI giả" theo quy tắc đơn giản, chỉ để thử giao diện — KHÔNG phản ánh chất lượng Nova thật.
- Ảnh lưu trong bộ nhớ; presigned URL trỏ về chính server này.

Chạy (trong backend/):  uv run python scripts/dev_server.py
Frontend (trong web/):  đặt NEXT_PUBLIC_API_URL=http://localhost:8787 trong .env.local rồi npm run dev
"""

from __future__ import annotations

import json
import re
import sys
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding="utf-8")  # console Windows mặc định cp1252

from app.ai import AI  # noqa: E402
from app.handler import App  # noqa: E402
from app.store import MemoryStore  # noqa: E402

PORT = 8787
ANH: dict[str, bytes] = {}


def _msg(content):
    return {"output": {"message": {"role": "assistant", "content": content}}, "usage": {"inputTokens": 500, "outputTokens": 50}}


def _tool(name, inp):
    return _msg([{"toolUse": {"toolUseId": uuid.uuid4().hex[:8], "name": name, "input": inp}}])


class AIGiaLocal:
    """Bắt chước Converse API bằng regex. Chỉ để thử giao diện."""

    def converse(self, modelId, messages, **kw):
        last = messages[-1]["content"]
        if any("image" in c for c in last):
            prompt = " ".join(c.get("text", "") for c in last)
            if "TỪNG Ô" in prompt:  # bước đọc ô (app/vision.py): số cố định theo ảnh để 2 lần đọc khớp nhau
                anh = next(c for c in last if "image" in c)["image"]["source"]["bytes"]
                so = str(1000 + sum(anh[:4000]) % 9000)
                return _msg([{"text": json.dumps({"o_trang": list(so), "o_do": ["5"], "chac_chan": True})}])
            return _msg([{"text": json.dumps({"loai": "dong_ho_dien", "khung_so": None, "goc_xoay": 0, "do_tin_cay": 0.9})}])
        if any("toolResult" in c for c in last):
            r = last[0]["toolResult"]["content"][0]["json"]
            if "da_tao_ban_nhap" in r:
                return _msg([{"text": f"(AI local) Đã tạo bản nháp: {r['da_tao_ban_nhap']}. Anh/chị bấm Duyệt nhé."}])
            return _msg([{"text": "(AI local) Kết quả: " + json.dumps(r, ensure_ascii=False)[:600]}])
        text = " ".join(c.get("text", "") for c in last).lower()
        if "kiểm tra hóa đơn" in text or "phan_bo" in text or "còn nợ:" in text:
            m = re.search(r"còn nợ: (\[.*?\])\n", " ".join(c.get("text", "") for c in last), re.S)
            ds = json.loads(m.group(1)) if m else []
            if ds:
                x = ds[0]
                return _msg([{"text": json.dumps({"phan_bo": [{"ma_hd": x["ma_hd"], "so_tien": x["con_no"]}],
                                                  "ly_do": "(AI local) chọn hóa đơn đầu tiên", "do_tin_cay": 0.6})}])
        m_anh = re.findall(r"\[ảnh (a\d+):.*?chỉ số đọc được=(\d+)", text)
        m_phong = re.findall(r"phòng\s*(\d+)|p(\d+)", text)
        phongs = [a or b for a, b in m_phong]
        if m_anh and phongs:
            ma, so = m_anh[0]
            return _tool("ghi_chi_so", {"phong": f"P{phongs[0]}", "loai": "dien", "gia_tri": int(so), "anh": ma.upper()})
        if "lập hóa đơn" in text:
            return _tool("lap_hoa_don", {})
        if "nợ" in text:
            return _tool("tra_cuu_cong_no", {})
        m = re.search(r"(điện|nước)\s*phòng\s*(\d+).*?(\d{2,})", text)
        if m:
            return _tool("ghi_chi_so", {"phong": f"P{m.group(2)}", "loai": "dien" if m.group(1) == "điện" else "nuoc",
                                        "gia_tri": int(m.group(3))})
        m = re.search(r"phòng\s*(\d+).*?(trừ|cộng)\s*(\d+)\s*k", text)
        if m:
            so = int(m.group(3)) * 1000 * (-1 if m.group(2) == "trừ" else 1)
            return _tool("them_dieu_chinh", {"phong": f"P{m.group(1)}", "mo_ta": text[:60], "so_tien": so})
        return _msg([{"text": "(AI local) Chế độ local chỉ hiểu vài câu mẫu: lập hóa đơn, ai còn nợ, "
                              "điện phòng 1 là 1500, phòng 3 trừ 200k, gửi ảnh + 'phòng 1'."}])


class FilesLocal:
    def tao_key(self, ct, thu_muc, content_type):
        return f"{ct}/{thu_muc}/{uuid.uuid4().hex}.jpg"

    def link_tai_len(self, key, content_type):
        return f"http://localhost:{PORT}/_s3/{key}"

    def link_xem(self, key):
        return f"http://localhost:{PORT}/_s3/{key}"

    def ghi_bytes(self, key, data):
        ANH[key] = data

    def doc_bytes(self, key):
        return ANH.get(key, b""), "jpeg"


store = MemoryStore()
app = App(store, AI(store, client=AIGiaLocal()), files_mod=FilesLocal())


class H(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET,POST,PUT,OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "content-type,authorization")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def _body(self) -> bytes:
        n = int(self.headers.get("content-length") or 0)
        return self.rfile.read(n) if n else b""

    def do_PUT(self):
        key = urlparse(self.path).path.removeprefix("/_s3/")
        ANH[key] = self._body()
        self.send_response(200)
        self._cors()
        self.end_headers()

    def _lambda(self, method):
        u = urlparse(self.path)
        if u.path.startswith("/_s3/"):
            data = ANH.get(u.path.removeprefix("/_s3/"), b"")
            self.send_response(200 if data else 404)
            self.send_header("content-type", "image/jpeg")
            self._cors()
            self.end_headers()
            self.wfile.write(data)
            return
        body = self._body().decode() if method == "POST" else None
        r = app.handle({
            "requestContext": {"http": {"method": method}}, "rawPath": u.path,
            "headers": dict(self.headers), "body": body,
            "queryStringParameters": {k: v[0] for k, v in parse_qs(u.query).items()} or None,
        })
        self.send_response(r["statusCode"])
        self.send_header("content-type", "application/json; charset=utf-8")
        self._cors()
        self.end_headers()
        self.wfile.write(r["body"].encode())

    def do_GET(self):
        self._lambda("GET")

    def do_POST(self):
        self._lambda("POST")


if __name__ == "__main__":
    print(f"Dev server: http://localhost:{PORT}  (AI GIẢ, dữ liệu trong bộ nhớ)")
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()

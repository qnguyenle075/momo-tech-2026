"""Bedrock và S3 giả để test toàn bộ luồng ở máy local (máy local không gọi được Nova)."""

from __future__ import annotations

import copy
import json
import uuid


def tra_loi(text: str) -> dict:
    return {"output": {"message": {"role": "assistant", "content": [{"text": text}]}},
            "usage": {"inputTokens": 1000, "outputTokens": 100}}


def goi_tool(name: str, inp: dict) -> dict:
    return {"output": {"message": {"role": "assistant", "content": [
        {"text": "<thinking>gọi tool</thinking>"},
        {"toolUse": {"toolUseId": uuid.uuid4().hex[:8], "name": name, "input": inp}},
    ]}}, "usage": {"inputTokens": 1200, "outputTokens": 60}}


def json_tra_ve(d: dict) -> dict:
    return tra_loi(json.dumps(d, ensure_ascii=False))


class FakeBedrock:
    """Trả lần lượt các phản hồi đã dựng sẵn; ghi lại các request để kiểm tra."""

    def __init__(self, *responses) -> None:
        self.responses = list(responses)
        self.calls: list[dict] = []

    def them(self, *responses) -> None:
        self.responses += list(responses)

    def converse(self, modelId: str, **kw) -> dict:
        self.calls.append(copy.deepcopy({"modelId": modelId, **kw}))
        if not self.responses:
            raise AssertionError("FakeBedrock hết phản hồi dựng sẵn")
        r = self.responses.pop(0)
        return r(kw) if callable(r) else r


def anh_jpeg(w: int = 400, h: int = 300) -> bytes:
    """Ảnh JPEG thật (để bước cắt/xoay bằng Pillow chạy được trong test)."""
    import io

    from PIL import Image

    out = io.BytesIO()
    Image.new("RGB", (w, h), (200, 200, 200)).save(out, "JPEG")
    return out.getvalue()


def doc_dong_ho(chi_so: int | None, chi_so_2: int | None = "giong", chac_chan: bool = True) -> list[dict]:
    """3 phản hồi cho một ảnh đồng hồ: định vị + 2 mô hình đọc từng ô."""
    chi_so_2 = chi_so if chi_so_2 == "giong" else chi_so_2

    def o(n):
        return {"o_trang": list(str(n)) if n is not None else [], "o_do": ["5"], "chac_chan": chac_chan and n is not None}

    return [
        json_tra_ve({"loai": "dong_ho_dien", "khung_so": [200, 300, 800, 450], "goc_xoay": 0, "do_tin_cay": 0.9}),
        json_tra_ve(o(chi_so)),
        json_tra_ve(o(chi_so_2)),
    ]


class FakeFiles:
    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}

    def tao_key(self, ct, thu_muc, content_type):
        return f"{ct}/{thu_muc}/{uuid.uuid4().hex}.jpg"

    def link_tai_len(self, key, content_type):
        self.objects[key] = anh_jpeg()
        return f"https://s3.example/{key}?put"

    def link_xem(self, key):
        return f"https://s3.example/{key}"

    def ghi_bytes(self, key, data):
        self.objects[key] = data

    def doc_bytes(self, key):
        return self.objects.get(key) or anh_jpeg(), "jpeg"

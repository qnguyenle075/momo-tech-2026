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


class FakeFiles:
    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}

    def tao_key(self, ct, thu_muc, content_type):
        return f"{ct}/{thu_muc}/{uuid.uuid4().hex}.jpg"

    def link_tai_len(self, key, content_type):
        self.objects[key] = b"fake-image"
        return f"https://s3.example/{key}?put"

    def link_xem(self, key):
        return f"https://s3.example/{key}"

    def doc_bytes(self, key):
        return self.objects.get(key, b"fake-image"), "jpeg"

"""
Gọi DeepSeek (API ngoài AWS, đội tự trả tiền) với giao diện giống Bedrock Converse, để dùng chung pipeline.

- Chỉ dùng cho ĐỌC ẢNH ĐỒNG HỒ (không chứa dữ liệu cá nhân). Biên lai và chat vẫn chạy trên Amazon Nova.
- Mã mô hình trong config: "deepseek:flash" (không suy nghĩ) hoặc "deepseek:flash-think" (suy nghĩ mức thấp).
- API key lấy từ config.DEEPSEEK_API_KEY (biến môi trường / payload nội bộ), KHÔNG nằm trong repo.
"""

from __future__ import annotations

import base64
import json
import urllib.error
import urllib.request

from . import config

URL = "https://api.deepseek.com/chat/completions"
TEN_MO_HINH = "deepseek-flash"


def la_deepseek(model_id: str) -> bool:
    return model_id.startswith("deepseek:")


def _doi_noi_dung(content: list[dict]) -> list[dict]:
    """Converse content blocks → OpenAI content blocks."""
    out = []
    for c in content:
        if "text" in c:
            out.append({"type": "text", "text": c["text"]})
        elif "image" in c:
            fmt = c["image"].get("format", "jpeg")
            b64 = base64.b64encode(c["image"]["source"]["bytes"]).decode()
            out.append({"type": "image_url", "image_url": {"url": f"data:image/{fmt};base64,{b64}", "detail": "high"}})
    return out


def converse(model_id: str, messages: list[dict], inferenceConfig: dict | None = None, **_) -> dict:
    if not config.DEEPSEEK_API_KEY:
        raise RuntimeError("Chưa cấu hình DEEPSEEK_API_KEY")
    nghi = model_id.endswith("-think")
    body = {
        "model": TEN_MO_HINH,
        "messages": [{"role": m["role"], "content": _doi_noi_dung(m["content"])} for m in messages],
        "max_tokens": 4000 if nghi else (inferenceConfig or {}).get("maxTokens", 400),
        "stream": False,
        "thinking": {"type": "enabled"} if nghi else {"type": "disabled"},
    }
    if nghi:
        body["reasoning_effort"] = "low"
    else:
        body["temperature"] = 0
    req = urllib.request.Request(
        URL, data=json.dumps(body).encode(), method="POST",
        headers={"Authorization": f"Bearer {config.DEEPSEEK_API_KEY}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as f:
            r = json.loads(f.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"DeepSeek lỗi {e.code}: {e.read()[:200]!r}") from e
    msg = r["choices"][0]["message"]
    u = r.get("usage", {})
    # Trả về đúng hình dạng Bedrock Converse để code phía trên không phải phân biệt
    return {
        "output": {"message": {"role": "assistant", "content": [{"text": msg.get("content") or ""}]}},
        "usage": {"inputTokens": u.get("prompt_tokens", 0), "outputTokens": u.get("completion_tokens", 0)},
    }

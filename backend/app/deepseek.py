"""
Gọi DeepSeek (API ngoài AWS, đội tự trả tiền) với giao diện giống Bedrock Converse, để dùng chung pipeline.

- Đọc ảnh đồng hồ (không chứa dữ liệu cá nhân).
- Chat có tool (khi MODEL_CHAT = "deepseek:flash"): dịch toolConfig / toolUse / toolResult của Converse sang
  function calling kiểu OpenAI và ngược lại. Dữ liệu chat (tên người thuê, tiền nợ) ra khỏi AWS → phải khai báo
  trong README; số điện thoại người thuê không bao giờ được đưa cho AI.
- Mã mô hình trong config: "deepseek:flash" (không suy nghĩ) hoặc "deepseek:flash-think" (suy nghĩ mức thấp, chỉ đọc ảnh).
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
    """Converse content blocks (text, image) → OpenAI content blocks."""
    out = []
    for c in content:
        if "text" in c:
            out.append({"type": "text", "text": c["text"]})
        elif "image" in c:
            fmt = c["image"].get("format", "jpeg")
            b64 = base64.b64encode(c["image"]["source"]["bytes"]).decode()
            out.append({"type": "image_url", "image_url": {"url": f"data:image/{fmt};base64,{b64}", "detail": "high"}})
    return out


def _doi_tin(messages: list[dict]) -> list[dict]:
    """Converse messages → OpenAI messages (toolUse → tool_calls, toolResult → role 'tool')."""
    out: list[dict] = []
    for m in messages:
        if m["role"] == "assistant":
            text = "".join(c.get("text", "") for c in m["content"])
            calls = [{"id": c["toolUse"]["toolUseId"], "type": "function",
                      "function": {"name": c["toolUse"]["name"],
                                   "arguments": json.dumps(c["toolUse"].get("input") or {}, ensure_ascii=False)}}
                     for c in m["content"] if "toolUse" in c]
            out.append({"role": "assistant", "content": text or None, **({"tool_calls": calls} if calls else {})})
            continue
        ket_qua = [c["toolResult"] for c in m["content"] if "toolResult" in c]
        for r in ket_qua:
            noi_dung = r["content"][0]
            out.append({"role": "tool", "tool_call_id": r["toolUseId"],
                        "content": json.dumps(noi_dung["json"], ensure_ascii=False) if "json" in noi_dung else noi_dung.get("text", "")})
        con_lai = [c for c in m["content"] if "toolResult" not in c]
        if con_lai:
            khoi = _doi_noi_dung(con_lai)
            # chỉ có chữ → gửi dạng chuỗi (gọn, mọi mô hình đều nhận)
            out.append({"role": "user", "content": "".join(k["text"] for k in khoi) if all(k["type"] == "text" for k in khoi) else khoi})
    return out


def _doi_tool(tool_config: dict) -> tuple[list[dict], str | None]:
    tools = [{"type": "function", "function": {"name": t["toolSpec"]["name"], "description": t["toolSpec"]["description"],
                                               "parameters": t["toolSpec"]["inputSchema"]["json"]}}
             for t in tool_config.get("tools") or []]
    chon = tool_config.get("toolChoice") or {}
    return tools, ("required" if "any" in chon else None)


def converse(model_id: str, messages: list[dict], inferenceConfig: dict | None = None, system: list[dict] | None = None,
             toolConfig: dict | None = None, **_) -> dict:
    if not config.DEEPSEEK_API_KEY:
        raise RuntimeError("Chưa cấu hình DEEPSEEK_API_KEY")
    nghi = model_id.endswith("-think")
    tin = _doi_tin(messages)
    if system:
        tin.insert(0, {"role": "system", "content": "\n".join(s["text"] for s in system)})
    body: dict = {
        "model": TEN_MO_HINH,
        "messages": tin,
        "max_tokens": 4000 if nghi else (inferenceConfig or {}).get("maxTokens", 400),
        "stream": False,
        "thinking": {"type": "enabled"} if nghi else {"type": "disabled"},
    }
    if nghi:
        body["reasoning_effort"] = "low"
    else:
        body["temperature"] = 0
    if toolConfig:
        body["tools"], chon = _doi_tool(toolConfig)
        if chon:
            body["tool_choice"] = chon
    req = urllib.request.Request(
        URL, data=json.dumps(body).encode(), method="POST",
        headers={"Authorization": f"Bearer {config.DEEPSEEK_API_KEY}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as f:
            r = json.loads(f.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"DeepSeek lỗi {e.code}: {e.read()[:200]!r}") from e
    return _ve_converse(r)


def _ve_converse(r: dict) -> dict:
    """Phản hồi OpenAI → đúng hình dạng Bedrock Converse để code phía trên không phải phân biệt."""
    ch = r["choices"][0]
    msg = ch["message"]
    content: list[dict] = []
    if msg.get("content"):
        content.append({"text": msg["content"]})
    for c in msg.get("tool_calls") or []:
        try:
            inp = json.loads(c["function"].get("arguments") or "{}")
        except json.JSONDecodeError:
            inp = {}
        content.append({"toolUse": {"toolUseId": c["id"], "name": c["function"]["name"], "input": inp if isinstance(inp, dict) else {}}})
    if not content:
        content.append({"text": ""})
    u = r.get("usage", {})
    dung = {"tool_calls": "tool_use", "content_filter": "content_filtered", "length": "max_tokens"}.get(ch.get("finish_reason"), "end_turn")
    return {
        "output": {"message": {"role": "assistant", "content": content}},
        "stopReason": dung,
        "usage": {"inputTokens": u.get("prompt_tokens", 0), "outputTokens": u.get("completion_tokens", 0)},
    }

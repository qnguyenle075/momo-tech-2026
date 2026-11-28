"""
Entrypoint chạy agent trên Amazon Bedrock AgentCore Runtime.

Lambda (cổng API) gọi InvokeAgentRuntime với payload:
  {"ct": "...", "text": "...", "anh": ["s3 key", ...], "cau_hinh": {TABLE_NAME, BUCKET_NAME, MODEL_CHAT, ...}}
Agent dùng CHUNG code với Lambda (app.agent, app.service, billing) và đọc/ghi cùng bảng DynamoDB.

Chỉ role của Lambda được phép gọi runtime này (resource-based policy), nên tin `ct` trong payload.
Deploy: bash infra/deploy_agentcore.sh (trong CloudShell).
"""

from __future__ import annotations

import os

from bedrock_agentcore.runtime import BedrockAgentCoreApp

app = BedrockAgentCoreApp()
_CACHE: dict = {}


def _ap_cau_hinh(cau_hinh: dict) -> None:
    """Cấu hình không bí mật được Lambda gửi kèm, để không phải đặt biến môi trường cho runtime."""
    from app import config

    for k in ("TABLE_NAME", "BUCKET_NAME", "MODEL_CHAT", "MODEL_VISION", "MODEL_VISION_2", "MODEL_DINH_VI",
              "PUBLIC_WEB_URL", "DEEPSEEK_API_KEY"):
        if k in cau_hinh and cau_hinh[k] is not None:
            setattr(config, k, str(cau_hinh[k]))
    for k, kieu in (("BUDGET_USD", float), ("QUOTA_AI_CALLS_PER_DAY", int), ("DEEPSEEK_BUDGET_USD", float)):
        if cau_hinh.get(k) is not None:
            setattr(config, k, kieu(cau_hinh[k]))
    config.REGION = os.environ.get("AWS_REGION", config.REGION)


def _agent():
    from app import config, files
    from app.agent import Agent, doc_anh_co_cache
    from app.ai import AI
    from app.service import Service
    from app.store import DynamoStore

    if _CACHE.get("table") != config.TABLE_NAME:
        store = DynamoStore(config.TABLE_NAME)
        ai = AI(store)
        _CACHE["agent"] = Agent(Service(store), ai, doc_anh=doc_anh_co_cache(store, ai, files))
        _CACHE["table"] = config.TABLE_NAME
    return _CACHE["agent"]


@app.entrypoint
def invoke(payload: dict) -> dict:
    from app.ai import HetLuot, HetNganSach
    from app.service import LoiNghiepVu

    _ap_cau_hinh(payload.get("cau_hinh") or {})
    try:
        kq = _agent().chay(str(payload["ct"]), str(payload.get("text") or ""), list(payload.get("anh") or []))
        return {"ok": True, **kq, "chay_tren": "agentcore"}
    except LoiNghiepVu as e:
        return {"ok": False, "status": 400, "loi": str(e)}
    except (HetNganSach, HetLuot) as e:
        return {"ok": False, "status": 429, "loi": str(e)}


if __name__ == "__main__":
    app.run()

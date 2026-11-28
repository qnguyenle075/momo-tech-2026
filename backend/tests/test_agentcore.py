import sys
import types

import pytest

from app import config
from tests.fakes import goi_tool, tra_loi
from tests.test_app import call, ctx, demo  # noqa: F401  (fixture)


def test_dung_agentcore_khi_co_arn(ctx, monkeypatch):
    app, bedrock = ctx
    tok = demo(app)
    monkeypatch.setattr(config, "AGENT_RUNTIME_ARN", "arn:aws:bedrock-agentcore:us-east-1:1:runtime/x")
    nhan = {}

    def gia(ct, text, anh):
        nhan.update(ct=ct, text=text, anh=anh)
        return {"ok": True, "tra_loi": "từ agentcore", "ban_nhap": [], "tool": [], "anh": {}, "chay_tren": "agentcore"}

    app.goi_agentcore = gia
    st, r = call(app, "POST", "/api/chat", {"text": "ai còn nợ"}, tok)
    assert st == 200 and r["chay_tren"] == "agentcore" and nhan["text"] == "ai còn nợ"
    assert bedrock.calls == []  # Lambda không tự gọi Nova


def test_agentcore_loi_thi_chay_trong_lambda(ctx, monkeypatch):
    app, bedrock = ctx
    tok = demo(app)
    monkeypatch.setattr(config, "AGENT_RUNTIME_ARN", "arn:x")

    def hong(*a):
        raise RuntimeError("AgentCore không phản hồi")

    app.goi_agentcore = hong
    bedrock.them(tra_loi("Chào anh"))
    st, r = call(app, "POST", "/api/chat", {"text": "chào"}, tok)
    assert st == 200 and r["chay_tren"] == "lambda" and r["tra_loi"] == "Chào anh"


def test_agentcore_bao_loi_nghiep_vu(ctx, monkeypatch):
    app, _ = ctx
    tok = demo(app)
    monkeypatch.setattr(config, "AGENT_RUNTIME_ARN", "arn:x")
    app.goi_agentcore = lambda *a: {"ok": False, "status": 429, "loi": "Hết lượt"}
    st, r = call(app, "POST", "/api/chat", {"text": "x"}, tok)
    assert st == 429 and r["loi"] == "Hết lượt"


def test_entrypoint_agentcore(monkeypatch):
    """Chạy entrypoint thật với SDK giả, store bộ nhớ, Bedrock giả."""
    sdk = types.ModuleType("bedrock_agentcore.runtime")

    class FakeApp:
        def entrypoint(self, fn):
            return fn

    sdk.BedrockAgentCoreApp = FakeApp
    monkeypatch.setitem(sys.modules, "bedrock_agentcore", types.ModuleType("bedrock_agentcore"))
    monkeypatch.setitem(sys.modules, "bedrock_agentcore.runtime", sdk)

    from app import store as store_mod
    from app.ai import AI
    from app.seed import tao_demo
    from app.service import Service
    from tests.fakes import FakeBedrock

    mem = store_mod.MemoryStore()
    monkeypatch.setattr(store_mod, "DynamoStore", lambda name: mem)
    tao_demo(Service(mem), "ctdemo")
    fake = FakeBedrock(goi_tool("tra_cuu_cong_no", {}), tra_loi("P2, P5 còn nợ"))
    monkeypatch.setattr(AI, "client", property(lambda self: fake))

    sys.modules.pop("agentcore_app", None)
    import agentcore_app

    agentcore_app._CACHE.clear()
    kq = agentcore_app.invoke({"ct": "ctdemo", "text": "ai còn nợ", "cau_hinh": {"TABLE_NAME": "bang-test"}})
    assert kq["ok"] and kq["chay_tren"] == "agentcore" and kq["tool"] == ["tra_cuu_cong_no"]
    assert config.TABLE_NAME == "bang-test"
    monkeypatch.setattr(config, "TABLE_NAME", "")


@pytest.fixture(autouse=True)
def _khoi_phuc_config(monkeypatch):
    monkeypatch.setattr(config, "TABLE_NAME", config.TABLE_NAME)
    monkeypatch.setattr(config, "REGION", config.REGION)

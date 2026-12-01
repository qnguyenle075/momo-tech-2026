import sys
import types

import pytest

from app import config
from tests.fakes import goi_tool, tra_loi
from tests.tro_giup import call, tai_khoan_thu


def test_dung_agentcore_khi_co_arn(ctx, monkeypatch):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    monkeypatch.setattr(config, "AGENT_RUNTIME_ARN", "arn:aws:bedrock-agentcore:us-east-1:1:runtime/x")
    nhan = {}

    def gia(ct, text, anh, phien_id=None):
        nhan.update(ct=ct, text=text, anh=anh, phien=phien_id)
        return {"ok": True, "tra_loi": "từ agentcore", "ban_nhap": [], "tool": [], "anh": {}, "chay_tren": "agentcore"}

    app.goi_agentcore = gia
    st, r = call(app, "POST", "/api/chat", {"text": "ai còn nợ"}, tok)
    assert st == 200 and r["chay_tren"] == "agentcore" and nhan["text"] == "ai còn nợ"
    assert bedrock.calls == []  # Lambda không tự gọi Nova


def test_agentcore_loi_thi_chay_trong_lambda(ctx, monkeypatch):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    monkeypatch.setattr(config, "AGENT_RUNTIME_ARN", "arn:x")

    def hong(*a):
        raise RuntimeError("AgentCore không phản hồi")

    app.goi_agentcore = hong
    bedrock.them(tra_loi("Chào anh"))
    st, r = call(app, "POST", "/api/chat", {"text": "chào"}, tok)
    assert st == 200 and r["chay_tren"] == "lambda" and r["tra_loi"] == "Chào anh"


def test_agentcore_bao_loi_nghiep_vu(ctx, monkeypatch):
    app, _ = ctx
    tok = tai_khoan_thu(app)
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
    from app.seed import dung_kich_ban
    from app.service import Service
    from tests.fakes import FakeBedrock

    mem = store_mod.MemoryStore()
    monkeypatch.setattr(store_mod, "DynamoStore", lambda name: mem)
    dung_kich_ban(Service(mem), "ctthu", "co_du_lieu")
    fake = FakeBedrock(goi_tool("tra_cuu_cong_no", {}), tra_loi("P2, P5 còn nợ"))
    monkeypatch.setattr(AI, "client", property(lambda self: fake))

    sys.modules.pop("agentcore_app", None)
    import agentcore_app

    agentcore_app._CACHE.clear()
    kq = agentcore_app.invoke({"ct": "ctthu", "text": "ai còn nợ", "cau_hinh": {"TABLE_NAME": "bang-test"}})
    assert kq["ok"] and kq["chay_tren"] == "agentcore" and kq["tool"] == ["tra_cuu_cong_no"]
    assert config.TABLE_NAME == "bang-test"
    monkeypatch.setattr(config, "TABLE_NAME", "")


@pytest.fixture(autouse=True)
def _khoi_phuc_config(monkeypatch):
    monkeypatch.setattr(config, "TABLE_NAME", config.TABLE_NAME)
    monkeypatch.setattr(config, "REGION", config.REGION)


def test_cau_hinh_gui_va_ap_cung_mot_danh_sach(monkeypatch):
    """Lambda gửi gì thì AgentCore áp đúng từng đó: một danh sách duy nhất trong config."""
    for k in config.CAU_HINH_GUI_AGENT:
        monkeypatch.setattr(config, k, getattr(config, k))  # khôi phục sau test
    gui = config.cau_hinh_gui_agent()
    assert set(gui) == {"TABLE_NAME", "BUCKET_NAME", "MODEL_CHAT", "MODEL_VISION", "MODEL_VISION_2", "MODEL_DINH_VI",
                        "DEEPSEEK_API_KEY", "DEEPSEEK_BUDGET_USD", "PUBLIC_WEB_URL", "BUDGET_USD",
                        "QUOTA_AI_CALLS_PER_DAY"}
    config.TABLE_NAME = "bang-cu"
    config.ap_cau_hinh({**gui, "BUDGET_USD": "7", "DEEPSEEK_BUDGET_USD": 1, "QUOTA_AI_CALLS_PER_DAY": "5",
                        "MODEL_VISION_2": "", "TABLE_NAME": None, "KHONG_CO_THAT": "x"})
    assert config.BUDGET_USD == 7.0 and config.DEEPSEEK_BUDGET_USD == 1.0 and config.QUOTA_AI_CALLS_PER_DAY == 5
    assert config.MODEL_VISION_2 == ""  # chuỗi rỗng có nghĩa (chỉ đọc 1 lần) nên vẫn được áp
    assert config.TABLE_NAME == "bang-cu"  # None thì giữ nguyên
    assert not hasattr(config, "KHONG_CO_THAT")

import io
import json

import pytest

from app import config, deepseek
from app.ai import AI
from app.store import MemoryStore
from tests.fakes import FakeBedrock, anh_jpeg, doc_dong_ho, json_tra_ve


class _Resp(io.BytesIO):
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.fixture
def gia_api(monkeypatch):
    gui = []

    def fake_urlopen(req, timeout=0):
        body = json.loads(req.data)
        gui.append({"body": body, "headers": dict(req.header_items())})
        text = json.dumps({"o_trang": list("11718"), "o_do": ["3"], "chac_chan": True})
        return _Resp(json.dumps({"choices": [{"message": {"content": text}}],
                                 "usage": {"prompt_tokens": 900, "completion_tokens": 40}}).encode())

    monkeypatch.setattr(deepseek.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(config, "DEEPSEEK_API_KEY", "sk-test")
    return gui


def test_dinh_dang_goi_api(gia_api):
    r = deepseek.converse("deepseek:flash", [{"role": "user", "content": [
        {"image": {"format": "jpeg", "source": {"bytes": b"abc"}}}, {"text": "đọc"}]}], {"maxTokens": 300})
    b = gia_api[0]["body"]
    assert b["model"] == "deepseek-flash" and b["thinking"] == {"type": "disabled"}
    img = b["messages"][0]["content"][0]["image_url"]
    assert img["url"].startswith("data:image/jpeg;base64,") and img["detail"] == "high"
    assert gia_api[0]["headers"]["Authorization"] == "Bearer sk-test"
    assert r["usage"]["inputTokens"] == 900
    assert json.loads(r["output"]["message"]["content"][0]["text"])["o_trang"] == list("11718")


def test_che_do_suy_nghi(gia_api):
    deepseek.converse("deepseek:flash-think", [{"role": "user", "content": [{"text": "x"}]}])
    b = gia_api[0]["body"]
    assert b["thinking"] == {"type": "enabled"} and b["reasoning_effort"] == "low" and "temperature" not in b


def test_pipeline_nova_cung_deepseek(gia_api, monkeypatch):
    """Định vị + đọc 1 bằng Nova (giả), đọc 2 bằng DeepSeek (giả) → khớp 11718."""
    monkeypatch.setattr(config, "MODEL_DINH_VI", "us.amazon.nova-pro-v1:0")
    monkeypatch.setattr(config, "MODEL_VISION", "us.amazon.nova-pro-v1:0")
    monkeypatch.setattr(config, "MODEL_VISION_2", "deepseek:flash")
    store = MemoryStore()
    nova = FakeBedrock(
        json_tra_ve({"loai": "dong_ho_dien", "khung_so": [200, 300, 800, 450], "goc_xoay": 0, "do_tin_cay": 0.9}),
        json_tra_ve({"o_trang": list("11718"), "o_do": ["3"], "chac_chan": True}),
    )
    d = AI(store, client=nova).doc_anh("ct", anh_jpeg())
    assert d["chi_so"] == 11718 and not d["can_chup_lai"]
    # Chi phí đếm RIÊNG: 2 lần Nova vào ngân sách AWS, 1 lần DeepSeek vào ngân sách của đội
    assert store.counters("USAGE", "TOTAL")["calls"] == 2 and store.counters("USAGE", "DEEPSEEK")["calls"] == 1


def test_het_tien_deepseek_chuyen_sang_nova(gia_api, monkeypatch):
    monkeypatch.setattr(config, "MODEL_DINH_VI", "deepseek:flash")
    store = MemoryStore()
    store.incr("USAGE", "DEEPSEEK", {"micro_usd": int(config.DEEPSEEK_BUDGET_USD * 1e6)})
    ai = AI(store, client=FakeBedrock())
    assert ai.bo_mo_hinh_anh() == config.ANH_DU_PHONG


def test_deepseek_loi_o_buoc_dinh_vi_thi_dung_nova(monkeypatch):
    monkeypatch.setattr(config, "MODEL_DINH_VI", "deepseek:flash")
    monkeypatch.setattr(config, "DEEPSEEK_API_KEY", "sk-test")

    def hong(*a, **k):
        raise OSError("mất mạng")

    monkeypatch.setattr(deepseek.urllib.request, "urlopen", hong)
    nova = FakeBedrock(*doc_dong_ho(11718))
    d = AI(MemoryStore(), client=nova).doc_anh("ct", anh_jpeg())
    assert d["chi_so"] == 11718 and all(c["modelId"].startswith("us.amazon.nova") for c in nova.calls)


def test_deepseek_loi_thi_chup_lai(monkeypatch):
    monkeypatch.setattr(config, "MODEL_VISION_2", "deepseek:flash")
    monkeypatch.setattr(config, "DEEPSEEK_API_KEY", "")  # thiếu key → lỗi → coi như không chắc
    nova = FakeBedrock(
        json_tra_ve({"loai": "dong_ho_dien", "khung_so": [200, 300, 800, 450], "goc_xoay": 0, "do_tin_cay": 0.9}),
        json_tra_ve({"o_trang": list("11718"), "o_do": [], "chac_chan": True}),
    )
    d = AI(MemoryStore(), client=nova).doc_anh("ct", anh_jpeg())
    assert d["can_chup_lai"] and d["chi_so"] is None


# ---------- chat có tool qua DeepSeek (MODEL_CHAT = "deepseek:flash") ----------

def _api_tra_loi(monkeypatch, *phan_hoi):
    """urlopen giả: trả lần lượt các message OpenAI dựng sẵn; ghi lại body đã gửi."""
    gui, ds = [], list(phan_hoi)

    def fake_urlopen(req, timeout=0):
        gui.append(json.loads(req.data))
        msg, ly_do = ds.pop(0)
        return _Resp(json.dumps({"choices": [{"message": msg, "finish_reason": ly_do}],
                                 "usage": {"prompt_tokens": 5000, "completion_tokens": 50}}).encode())

    monkeypatch.setattr(deepseek.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(config, "DEEPSEEK_API_KEY", "sk-test")
    return gui


def test_doi_tool_qua_lai_voi_converse(monkeypatch):
    gui = _api_tra_loi(monkeypatch, (
        {"content": None, "tool_calls": [{"id": "call_1", "type": "function",
                                          "function": {"name": "xem_phong", "arguments": "{\"phong\": \"P2\"}"}}]}, "tool_calls"))
    tools = {"tools": [{"toolSpec": {"name": "xem_phong", "description": "d", "inputSchema": {"json": {"type": "object"}}}}],
             "toolChoice": {"any": {}}}
    msgs = [
        {"role": "user", "content": [{"text": "P2 sao rồi"}]},
        {"role": "assistant", "content": [{"text": ""}, {"toolUse": {"toolUseId": "t0", "name": "xem_phong", "input": {"phong": "P1"}}}]},
        {"role": "user", "content": [{"toolResult": {"toolUseId": "t0", "content": [{"json": {"phong": "P1"}}], "status": "success"}}]},
    ]
    r = deepseek.converse("deepseek:flash", msgs, {"maxTokens": 800}, system=[{"text": "SYS"}], toolConfig=tools)
    b = gui[0]
    assert b["messages"][0] == {"role": "system", "content": "SYS"}
    assert b["messages"][2]["tool_calls"][0]["function"] == {"name": "xem_phong", "arguments": "{\"phong\": \"P1\"}"}
    assert b["messages"][3] == {"role": "tool", "tool_call_id": "t0", "content": "{\"phong\": \"P1\"}"}
    assert b["tools"][0]["function"]["name"] == "xem_phong" and b["tool_choice"] == "required"
    assert r["stopReason"] == "tool_use"
    assert r["output"]["message"]["content"] == [{"toolUse": {"toolUseId": "call_1", "name": "xem_phong", "input": {"phong": "P2"}}}]


def test_agent_chat_bang_deepseek(monkeypatch, ctx):
    """Cả vòng agent chạy qua DeepSeek: gọi tool → tạo bản nháp → trả lời; không gọi Bedrock lần nào."""
    from tests.tro_giup import call, tai_khoan_thu

    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    _, s = call(app, "GET", "/api/state", token=tok)
    moc = s["phong"][1]["chi_so_truoc"]["dien"]
    monkeypatch.setattr(config, "MODEL_CHAT", "deepseek:flash")
    _api_tra_loi(monkeypatch,
                 ({"content": None, "tool_calls": [{"id": "c1", "type": "function", "function": {
                     "name": "ghi_chi_so", "arguments": json.dumps({"phong": "P2", "loai": "dien", "gia_tri": moc + 60})}}]}, "tool_calls"),
                 ({"content": "Đã tạo bản nháp chỉ số điện P2, anh bấm Duyệt nhé."}, "stop"))
    _, r = call(app, "POST", "/api/chat", {"text": f"điện phòng 2 là {moc + 60}"}, tok)
    assert r["mo_hinh"] == "deepseek:flash" and r["ban_nhap"][0]["payload"]["gia_tri"] == moc + 60
    assert bedrock.calls == []
    assert app.ai.s.counters("USAGE", "DEEPSEEK")["calls"] == 2  # tính vào ngân sách DeepSeek riêng


def test_deepseek_loi_thi_ca_luot_chuyen_sang_nova(monkeypatch, ctx):
    from tests.fakes import tra_loi
    from tests.tro_giup import call, tai_khoan_thu

    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    monkeypatch.setattr(config, "MODEL_CHAT", "deepseek:flash")
    monkeypatch.setattr(config, "DEEPSEEK_API_KEY", "")  # thiếu key / hết tiền
    bedrock.them(tra_loi("Dạ P2 chưa chốt số ạ."))
    _, r = call(app, "POST", "/api/chat", {"text": "phòng 2 chốt số chưa"}, tok)
    assert r["tra_loi"] == "Dạ P2 chưa chốt số ạ." and r["mo_hinh"] == "us.amazon.nova-pro-v1:0"


def test_khong_dua_so_dien_thoai_cho_ai():
    from app import ngu_canh
    from app.seed import dung_kich_ban
    from app.service import Service

    svc = Service(MemoryStore())
    dung_kich_ban(svc, "c", "co_du_lieu")
    kq = ngu_canh.xem_phong(svc, "c", "P1")
    assert "sdt" not in kq and kq["co_sdt"] is True
    assert "0900000001" not in json.dumps(kq) and "0900000001" not in ngu_canh.anh_chup(svc, "c")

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


def test_bien_lai_khong_gui_ra_ngoai(gia_api, monkeypatch):
    monkeypatch.setattr(config, "MODEL_DINH_VI", "deepseek:flash")
    nova = FakeBedrock(json_tra_ve({"loai": "bien_lai", "so_tien": 500000, "do_tin_cay": 0.9}))
    d = AI(MemoryStore(), client=nova).doc_anh("ct", anh_jpeg(), bien_lai=True)
    assert d["so_tien"] == 500000 and gia_api == [] and nova.calls[0]["modelId"].startswith("us.amazon.nova")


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

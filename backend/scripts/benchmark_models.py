"""
Benchmark mô hình trên Amazon Bedrock cho dự án (việc T1 trong PROJECT.md).

Đo trên từng mô hình:
  - Văn bản: có gọi đúng tool với đúng tham số không (câu lệnh tiếng Việt của chủ trọ)
  - Ảnh: đọc đúng chỉ số đồng hồ / số tiền biên lai không (nếu mô hình nhận ảnh)
  - Độ trễ, số token vào/ra, chi phí ước tính (nếu có file giá)

Cách dùng (trong thư mục backend/, đã `aws configure` với tài khoản BTC):
  uv run python scripts/benchmark_models.py --region us-east-1 --list
  uv run python scripts/benchmark_models.py --region us-east-1                 # chạy DEFAULT_MODELS
  (Trên CloudShell: pip3 install --upgrade boto3 rồi python3 scripts/benchmark_models.py ...)
  uv run python scripts/benchmark_models.py --region us-east-1 --models amazon.nova-lite-v1:0 deepseek.v3-v1:0
  uv run python scripts/benchmark_models.py ... --gia scripts/gia.json         # tính chi phí

File giá (USD / 1 triệu token, lấy từ trang giá Bedrock):
  {"amazon.nova-lite-v1:0": {"input": 0.06, "output": 0.24}}
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import boto3
from botocore.exceptions import ClientError

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))  # dùng đúng prompt + luật đọc ảnh của sản phẩm
from app import config as app_config  # noqa: E402
from app.ai import AI  # noqa: E402
from app.store import MemoryStore  # noqa: E402
CASES = ROOT / "benchmark_cases.json"
IMG_DIR = ROOT.parent.parent / "demo-data" / "benchmark"
OUT_DIR = ROOT / "results"

SYSTEM = (
    "Bạn là trợ lý quản lý phòng trọ cho chủ trọ ở Việt Nam. Hôm nay là 28/11/2026. "
    "Nhà trọ có các phòng P1 đến P6. Khi chủ trọ yêu cầu một việc, hãy gọi đúng MỘT tool phù hợp. "
    "Số tiền luôn là số nguyên VND (2tr5 = 2500000, 3k5 = 3500, một trăm rưỡi = 150000). "
    "Khoản trừ dùng số âm. Kỳ có dạng YYYY-MM. KHÔNG tự tính tổng tiền. "
    "Nếu câu nói không liên quan đến quản lý phòng trọ thì trả lời ngắn, không gọi tool."
)

# Theo FAQ BTC: gọi qua inference profile; role của Lambda/AgentCore CHỈ được gọi Amazon Nova.
# Các biến thể ":24k", ":300k" là provisioned throughput (bị cấm) nên không dùng.
DEFAULT_MODELS = [
    "us.amazon.nova-2-lite-v1:0",  # đọc được ảnh, đời mới
    "us.amazon.nova-lite-v1:0",    # đọc được ảnh
    "us.amazon.nova-micro-v1:0",   # chỉ văn bản, rẻ nhất
]

PHONG = {"type": "string", "description": "Mã phòng, ví dụ P3"}


def _tool(name: str, desc: str, props: dict, required: list[str]) -> dict:
    return {
        "toolSpec": {
            "name": name,
            "description": desc,
            "inputSchema": {"json": {"type": "object", "properties": props, "required": required}},
        }
    }


TOOLS = [
    _tool(
        "tao_nha_tro",
        "Tạo nhà trọ mới với số phòng và bảng giá",
        {
            "so_phong": {"type": "integer"},
            "gia_phong": {"type": "integer", "description": "VND/tháng"},
            "don_gia_dien": {"type": "integer", "description": "VND/số"},
            "cach_tinh_nuoc": {"type": "string", "enum": ["theo_khoi", "theo_nguoi"]},
            "don_gia_nuoc": {"type": "integer"},
            "phi_co_dinh": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "ten": {"type": "string"},
                        "so_tien": {"type": "integer"},
                        "theo_nguoi": {"type": "boolean"},
                    },
                    "required": ["ten", "so_tien"],
                },
            },
        },
        ["so_phong", "gia_phong", "don_gia_dien", "cach_tinh_nuoc", "don_gia_nuoc"],
    ),
    _tool(
        "ghi_chi_so",
        "Ghi chỉ số đồng hồ điện hoặc nước của một phòng cho kỳ hiện tại",
        {"phong": PHONG, "loai": {"type": "string", "enum": ["dien", "nuoc"]}, "gia_tri": {"type": "integer"}},
        ["phong", "loai", "gia_tri"],
    ),
    _tool(
        "sua_hoa_don",
        "Thêm khoản điều chỉnh (cộng hoặc trừ) vào hóa đơn kỳ hiện tại của một phòng",
        {"phong": PHONG, "mo_ta": {"type": "string"}, "so_tien": {"type": "integer", "description": "âm = trừ"}},
        ["phong", "mo_ta", "so_tien"],
    ),
    _tool(
        "cap_nhat_so_nguoi",
        "Cập nhật số người đang ở trong phòng",
        {"phong": PHONG, "so_nguoi": {"type": "integer"}},
        ["phong", "so_nguoi"],
    ),
    _tool("lap_hoa_don", "Lập hóa đơn nháp cho tất cả phòng trong một kỳ", {"ky": {"type": "string"}}, ["ky"]),
    _tool(
        "tra_cuu_cong_no",
        "Tra cứu các phòng còn nợ tiền",
        {"ky": {"type": "string", "description": "bỏ trống = kỳ hiện tại"}},
        [],
    ),
    _tool(
        "tra_cuu_doanh_thu",
        "Tra cứu tổng doanh thu đã thu trong khoảng kỳ",
        {"tu_ky": {"type": "string"}, "den_ky": {"type": "string"}},
        ["tu_ky", "den_ky"],
    ),
    _tool(
        "soan_tin_nhan",
        "Soạn tin nhắn gửi hóa đơn hoặc nhắc nợ cho một phòng",
        {"phong": PHONG, "muc_nhac": {"type": "string", "enum": ["gui_hoa_don", "nhe_nhang", "nghiem_khac"]}},
        ["phong", "muc_nhac"],
    ),
]

VISION_PROMPT = {
    "dong_ho": 'Đọc chỉ số trên đồng hồ trong ảnh. Chỉ trả về JSON: {"chi_so": <số nguyên>, "do_tin_cay": <0..1>}',
    "bien_lai": (
        "Đọc biên lai chuyển khoản trong ảnh. Chỉ trả về JSON: "
        '{"so_tien": <số nguyên VND>, "noi_dung": "...", "thoi_gian": "...", "ma_giao_dich": "..."}'
    ),
}


# ---------- chọn model ----------

def list_models(bedrock) -> list[dict]:
    out = []
    for m in bedrock.list_foundation_models()["modelSummaries"]:
        mid = m["modelId"].lower()
        if "nova" in mid or "deepseek" in mid:
            out.append(m)
    return out


def resolve_invoke_id(bedrock, model: dict, region: str) -> str | None:
    """Model chỉ hỗ trợ INFERENCE_PROFILE thì phải gọi qua profile (vd us.xxx)."""
    if "ON_DEMAND" in model.get("inferenceTypesSupported", []):
        return model["modelId"]
    try:
        profiles = bedrock.list_inference_profiles(typeEquals="SYSTEM_DEFINED")["inferenceProfileSummaries"]
    except ClientError:
        return None
    geo = region.split("-")[0]  # us / eu / ap
    cands = [
        p["inferenceProfileId"]
        for p in profiles
        if any(model["modelId"] in x.get("modelArn", "") for x in p.get("models", []))
    ]
    cands.sort(key=lambda pid: (not pid.startswith(geo + "."), pid))
    return cands[0] if cands else None


# ---------- chấm điểm ----------

def _so_phong(v) -> str:
    return "".join(re.findall(r"\d+", str(v)))


def check_args(expect: dict, got: dict) -> list[str]:
    sai = []
    for k, v in expect.items():
        g = got.get(k)
        if k == "phong":
            ok = _so_phong(g) == str(v)
        elif isinstance(v, int):
            try:
                ok = int(g) == v
            except (TypeError, ValueError):
                ok = False
        else:
            ok = str(g).strip().lower() == str(v).lower()
        if not ok:
            sai.append(f"{k}: mong {v!r}, nhận {g!r}")
    return sai


def _text_of(content: list[dict]) -> str:
    return "".join(c.get("text", "") for c in content)


def _parse_json(text: str) -> dict | None:
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return None


# ---------- chạy ----------

def run_text(rt, model_id: str, case: dict) -> dict:
    t0 = time.perf_counter()
    try:
        r = rt.converse(
            modelId=model_id,
            system=[{"text": SYSTEM}],
            messages=[{"role": "user", "content": [{"text": case["prompt"]}]}],
            toolConfig={"tools": TOOLS},
            inferenceConfig={"maxTokens": 512, "temperature": 0},
        )
    except ClientError as e:
        return {"id": case["id"], "ok": False, "loi": e.response["Error"]["Message"][:200]}
    ms = int((time.perf_counter() - t0) * 1000)
    content = r["output"]["message"]["content"]
    calls = [c["toolUse"] for c in content if "toolUse" in c]
    usage = r.get("usage", {})
    res = {
        "id": case["id"],
        "ms": ms,
        "in": usage.get("inputTokens", 0),
        "out": usage.get("outputTokens", 0),
        "tool": calls[0]["name"] if calls else None,
        "args": calls[0]["input"] if calls else None,
        "text": _text_of(content)[:200],
    }
    if case["expect_tool"] is None:
        res["ok"] = not calls
        res["sai"] = [] if res["ok"] else [f"không nên gọi tool, đã gọi {res['tool']}"]
    elif res["tool"] != case["expect_tool"]:
        res["ok"], res["sai"] = False, [f"tool: mong {case['expect_tool']}, nhận {res['tool']}"]
    else:
        res["sai"] = check_args(case["expect_args"], res["args"] or {})
        res["ok"] = not res["sai"]
    return res


PRESETS = {
    # tên: (mô hình định vị, [mô hình đọc 1, mô hình đọc 2])
    "lite+2lite": ("us.amazon.nova-lite-v1:0", ["us.amazon.nova-2-lite-v1:0", "us.amazon.nova-lite-v1:0"]),
    "pro+lite": ("us.amazon.nova-pro-v1:0", ["us.amazon.nova-pro-v1:0", "us.amazon.nova-lite-v1:0"]),
    "pro+2lite": ("us.amazon.nova-pro-v1:0", ["us.amazon.nova-pro-v1:0", "us.amazon.nova-2-lite-v1:0"]),
    # DeepSeek V4.1 Flash (ngoài AWS, cần biến môi trường DEEPSEEK_API_KEY)
    "pro+ds": ("us.amazon.nova-pro-v1:0", ["us.amazon.nova-pro-v1:0", "deepseek:flash"]),
    "ds+ds-think": ("deepseek:flash", ["deepseek:flash", "deepseek:flash-think"]),
}


def ten(m: str) -> str:
    return m.split(".")[2] if m.count(".") >= 2 else m


def run_vision(ai: AI, preset: str, case: dict) -> dict | None:
    """Chạy ĐÚNG pipeline sản phẩm (ai.doc_anh → app/vision.py) với bộ mô hình của preset."""
    path = IMG_DIR / case["file"]
    if not path.exists():
        return None
    dinh_vi, doc = PRESETS[preset]
    app_config.MODEL_DINH_VI, app_config.MODEL_VISION = dinh_vi, doc[0]
    app_config.MODEL_VISION_2 = doc[1] if len(doc) > 1 else ""
    truoc = ai.s.counters("USAGE", "TOTAL")
    t0 = time.perf_counter()
    try:
        d = ai.doc_anh("benchmark", path.read_bytes(), "jpeg")
    except ClientError as e:
        return {"id": case["file"], "ok": False, "loi": e.response["Error"]["Message"][:200], "ket_qua": "loi"}
    except Exception as e:  # vd DeepSeek lỗi ở bước định vị
        return {"id": case["file"], "ok": False, "loi": str(e)[:200], "ket_qua": "loi"}
    ms = int((time.perf_counter() - t0) * 1000)
    sau = ai.s.counters("USAGE", "TOTAL")
    base = {"id": case["file"], "ghi_chu": case.get("ghi_chu", ""), "ms": ms,
            "in": sau.get("tin", 0) - truoc.get("tin", 0), "out": sau.get("tout", 0) - truoc.get("tout", 0),
            "micro_usd": sau.get("micro_usd", 0) - truoc.get("micro_usd", 0)}
    dung = case["expect"]["chi_so"]
    if d.get("can_chup_lai"):
        kq = "chup_lai_hop_ly" if case.get("kho") else "chup_lai_thua"
    else:
        kq = "dung" if d.get("chi_so") == dung else "SAI_NGUY_HIEM"
    chi_tiet = [f"{ten(c['model'])[:14]}={''.join(c['o_trang'])}|{''.join(map(str, c['o_do']))}"
                f"{'' if c['chac_chan'] else '?'}" for c in d.get("chi_tiet_doc", [])]
    return {**base, "doc_duoc": {"loai": d.get("loai"), "chi_so": d.get("chi_so"), "khung": d.get("khung_so"),
                                 "xoay": d.get("goc_xoay"), "ly_do": d.get("ly_do_chup_lai"), "tung_mo_hinh": chi_tiet},
            "mong_doi": dung, "ket_qua": kq, "ok": kq in ("dung", "chup_lai_hop_ly"),
            "sai": [] if kq != "SAI_NGUY_HIEM" else [f"đọc {d.get('chi_so')}, đúng là {dung}"]}


def summarize(name: str, rows: list[dict], gia: dict | None) -> str:
    ran = [r for r in rows if "ms" in r]
    loi = [r for r in rows if "loi" in r]
    ok = sum(r["ok"] for r in rows)
    s = f"{name}: đúng {ok}/{len(rows)}"
    if ran:
        tin = sum(r["in"] for r in ran)
        tout = sum(r["out"] for r in ran)
        s += f" · trễ TB {sum(r['ms'] for r in ran) // len(ran)} ms · token {tin}/{tout}"
        if gia:
            usd = (tin * gia["input"] + tout * gia["output"]) / 1e6
            s += f" · ~${usd / len(ran) * 1000:.3f} / 1000 lượt"
    if loi:
        s += f" · {len(loi)} lỗi API (vd: {loi[0]['loi']})"
    return s


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--region", default="us-east-1")
    ap.add_argument("--list", action="store_true", help="chỉ liệt kê model Nova/DeepSeek có trong region")
    ap.add_argument("--models", nargs="*", help="modelId hoặc inference profile (mặc định: DEFAULT_MODELS)")
    ap.add_argument("--gia", type=Path, help="file JSON giá USD/1M token theo modelId")
    ap.add_argument("--chi-anh", action="store_true", help="chỉ chạy phần đọc ảnh (bỏ 12 câu văn bản)")
    ap.add_argument("--presets", nargs="*", help="bộ mô hình đọc ảnh cần thử (mặc định: tất cả trong PRESETS)")
    a = ap.parse_args()

    session = boto3.Session(region_name=a.region)
    bedrock = session.client("bedrock")
    rt = session.client("bedrock-runtime")

    models = list_models(bedrock)
    if a.list:
        for m in models:
            print(
                f"{m['modelId']:45} vào={','.join(m.get('inputModalities', [])):15} "
                f"kiểu gọi={','.join(m.get('inferenceTypesSupported', []))}"
            )
        return 0

    by_id = {m["modelId"]: m for m in models}
    chosen = a.models or DEFAULT_MODELS

    cases = json.loads(CASES.read_text(encoding="utf-8"))
    gia_all = json.loads(a.gia.read_text(encoding="utf-8")) if a.gia else {}
    OUT_DIR.mkdir(exist_ok=True)
    report, lines = {}, []

    # ---- Phần văn bản: từng mô hình chat ----
    for mid in ([] if a.chi_anh else chosen):
        # Cho phép truyền thẳng inference profile (us./global./apac.) như BTC hướng dẫn
        base = re.sub(r"^(us|global|apac|eu)\.", "", mid)
        m = by_id.get(base, {"modelId": base, "inferenceTypesSupported": ["ON_DEMAND"]})
        invoke_id = mid if base != mid else (resolve_invoke_id(bedrock, m, a.region) or mid)
        print(f"\n=== {mid} (gọi bằng {invoke_id}) ===")
        text_rows = []
        for c in cases["text"]:
            r = run_text(rt, invoke_id, c)
            text_rows.append(r)
            print(f"  [{'OK ' if r['ok'] else 'SAI'}] {r['id']}: {r.get('loi') or '; '.join(r.get('sai', []))}")
        lines.append(summarize(f"{mid} [văn bản]", text_rows, gia_all.get(mid)))
        report[mid] = {"invoke_id": invoke_id, "text": text_rows}

    # ---- Phần ảnh: pipeline nhiều bước của sản phẩm, theo từng bộ mô hình ----
    if a.chi_anh or a.presets:
        ai = AI(MemoryStore(), client=rt)
        app_config.BUDGET_USD, app_config.QUOTA_AI_CALLS_PER_DAY = 1e9, 10**9
        for preset in (a.presets or list(PRESETS)):
            dinh_vi, doc = PRESETS[preset]
            print(f"\n=== ẢNH · {preset}: định vị {ten(dinh_vi)} · đọc {[ten(d) for d in doc]} ===")
            rows = []
            for c in cases["vision"]:
                r = run_vision(ai, preset, c)
                if r is None:
                    print(f"  [BỎ QUA] {c['file']}: chưa có ảnh trong demo-data/benchmark/")
                    continue
                rows.append(r)
                nhan = {"dung": "ĐÚNG", "chup_lai_hop_ly": "CHỤP LẠI (ok)", "chup_lai_thua": "CHỤP LẠI (thừa)",
                        "SAI_NGUY_HIEM": "❌ SAI NGUY HIỂM"}.get(r.get("ket_qua"), "LỖI")
                print(f"  [{nhan}] {r.get('ghi_chu') or r['id']}: mong {r.get('mong_doi')} → {r.get('loi') or r.get('doc_duoc')}")
            dem = {k: sum(r.get("ket_qua") == k for r in rows) for k in ("dung", "chup_lai_hop_ly", "chup_lai_thua", "SAI_NGUY_HIEM")}
            usd = sum(r.get("micro_usd", 0) for r in rows) / 1e6
            ms = sum(r.get("ms", 0) for r in rows) // max(1, len(rows))
            lines.append(f"ẢNH {preset}: đúng {dem['dung']} · chụp lại hợp lý {dem['chup_lai_hop_ly']} · "
                         f"chụp lại thừa {dem['chup_lai_thua']} · ❌ SAI NGUY HIỂM {dem['SAI_NGUY_HIEM']} · "
                         f"trễ TB {ms} ms · ~${usd / max(1, len(rows)) * 1000:.2f}/1000 ảnh")
            report[f"anh-{preset}"] = rows

    print("\n===== TỔNG KẾT =====")
    print("\n".join(lines))
    out = OUT_DIR / f"benchmark-{datetime.now():%Y%m%d-%H%M%S}.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nChi tiết: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

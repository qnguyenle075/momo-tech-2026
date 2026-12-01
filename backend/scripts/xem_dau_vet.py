"""
Xem DẤU VẾT các lượt chat của một tài khoản (AI nhận gì, trả gì từng vòng, gọi tool gì, bộ chặn nào can thiệp),
và CHẠY LẠI một câu trên BẢN SAO dữ liệu tài khoản (trong bộ nhớ, không đụng dữ liệu thật) để thử cách sửa.
Dùng khi lỗi chỉ xảy ra trên tài khoản thật mà benchmark_chat.py vẫn đạt.

Chạy trong CloudShell (thư mục backend/):
  python3 scripts/xem_dau_vet.py <tên đăng nhập>                       # 3 lượt gần nhất
  python3 scripts/xem_dau_vet.py <tên> --so-luot 8 --system             # kèm system prompt (sổ trọ) lượt cuối
  python3 scripts/xem_dau_vet.py <tên> --lich-su                        # cuộc trò chuyện gần nhất (AI thấy 10 cặp cuối)
  python3 scripts/xem_dau_vet.py <tên> --chay-lai "thêm thông tin người ở phòng 1"
  python3 scripts/xem_dau_vet.py <tên> --chay-lai "..." --bo-lich-su    # thử trong cuộc trò chuyện MỚI (không lịch sử)
  python3 scripts/xem_dau_vet.py <tên> --chay-lai "..." --model deepseek:flash
Chạy lại tốn một lượt gọi AI thật (vài phần mười cent), không tính vào bộ đếm chi phí của hệ thống.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import config  # noqa: E402
from app.store import MemoryStore  # noqa: E402

TABLE = os.environ.get("TABLE_NAME") or "phongtro-data"


def bang():
    import boto3

    return boto3.resource("dynamodb", region_name="us-east-1").Table(TABLE)


def doc(t, pk: str, sk: str) -> dict | None:
    it = t.get_item(Key={"pk": pk, "sk": sk}).get("Item")
    return json.loads(it["data"]) if it and "data" in it else None


def in_luot(luot: dict) -> None:
    print(f"\n══════ {luot['luc'][:19]} · chủ trọ: {luot['chu_tro']}")
    for b in luot["buoc"]:
        if "gui_ai" in b:
            print(f"  [gửi AI] ({b['so_tin_lich_su']} tin lịch sử, {b['mo_hinh']}) {b['gui_ai'][:300]!r}")
        elif "ai_tra" in b:
            tool = ", ".join(f"{g['ten']}({json.dumps(g['vao'], ensure_ascii=False)})" for g in b["goi_tool"])
            print(f"  [AI trả] {b['ai_tra'][:400]!r}" + (f"\n           → gọi: {tool}" if tool else "") + f"  [{b.get('dung')}]")
        elif "tool" in b:
            print(f"  [tool {b['tool']}] {b['ket_qua'][:300]}")
        elif "chan" in b:
            print(f"  [CHẶN] {b['chan']}" + (f" — trước: {b['truoc'][:200]!r}" if b.get("truoc") else ""))
        elif "tra_loi_chu_tro" in b:
            print(f"  [chủ trọ nhận] {b['tra_loi_chu_tro']}")


def chay_lai(t, ct: str, text: str, bo_lich_su: bool, model: str | None) -> None:
    import boto3
    from boto3.dynamodb.conditions import Key

    from app.agent import Agent
    from app.ai import AI
    from app.service import Service

    mem = MemoryStore()
    kw = {"KeyConditionExpression": Key("pk").eq(f"CT#{ct}")}
    while True:  # chép toàn bộ dữ liệu nhà trọ sang bộ nhớ
        r = t.query(**kw)
        for it in r["Items"]:
            if "data" in it:
                mem.put(it["pk"], it["sk"], json.loads(it["data"]))
        if "LastEvaluatedKey" not in r:
            break
        kw["ExclusiveStartKey"] = r["LastEvaluatedKey"]
    from app import phien

    # Chạy tiếp trong cuộc trò chuyện gần nhất (như chủ trọ gõ thêm), hoặc cuộc trò chuyện mới nếu --bo-lich-su
    ds = phien.danh_sach(mem, ct)
    phien_id = None if bo_lich_su or not ds else ds[0]["id"]
    if model:
        config.MODEL_CHAT = model
    config.BUDGET_USD, config.QUOTA_AI_CALLS_PER_DAY = 1e9, 10**9
    agent = Agent(Service(mem), AI(mem, client=boto3.client("bedrock-runtime", region_name="us-east-1")))
    kq = agent.chay(ct, text, phien_id=phien_id)
    print(f"\n>>> CHẠY LẠI trên bản sao ({config.MODEL_CHAT}{', KHÔNG lịch sử' if bo_lich_su else ''}):")
    in_luot(mem.get(f"CT#{ct}", "DAUVET")["luot"][-1])
    print(f"\nbản nháp tạo ra (chỉ trong bản sao): {[n['mo_ta'] for n in kq['ban_nhap']]}")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ten_dang_nhap")
    ap.add_argument("--so-luot", type=int, default=3)
    ap.add_argument("--system", action="store_true", help="in system prompt (gồm SỔ TRỌ) của lượt cuối")
    ap.add_argument("--lich-su", action="store_true", help="in lịch sử chat đang lưu (mô hình thấy 10 cặp gần nhất)")
    ap.add_argument("--chay-lai", metavar="CAU")
    ap.add_argument("--bo-lich-su", action="store_true", help="khi chạy lại: bỏ lịch sử chat")
    ap.add_argument("--model")
    a = ap.parse_args()

    t = bang()
    login = doc(t, f"LOGIN#{a.ten_dang_nhap.strip().lower()}", "-")
    if not login:
        print("Không có tài khoản này")
        return 1
    ct = login["ct"]
    vet = doc(t, f"CT#{ct}", "DAUVET") or {}
    if not vet.get("luot"):
        print("Chưa có dấu vết (dấu vết chỉ ghi từ bản deploy có tính năng này trở đi).")
    for luot in vet.get("luot", [])[-a.so_luot:]:
        in_luot(luot)
    if a.system and vet.get("system_luot_cuoi"):
        print("\n══════ SYSTEM PROMPT lượt cuối ══════\n" + vet["system_luot_cuoi"])
    if a.lich_su:
        from boto3.dynamodb.conditions import Key

        r = t.query(KeyConditionExpression=Key("pk").eq(f"CT#{ct}") & Key("sk").begins_with("PHIEN#"))
        ds = [json.loads(i["data"]) for i in r["Items"]]
        cu = (doc(t, f"CT#{ct}", "CHAT") or {}).get("tin") or []  # dữ liệu trước khi có phiên
        gan = max(ds, key=lambda p: p["cap_nhat_luc"]) if ds else {"tieu_de": "(lịch sử cũ)", "tin": cu}
        print(f"\n══════ CUỘC TRÒ CHUYỆN GẦN NHẤT: {gan['tieu_de']} ══════")
        for m in gan["tin"]:
            print(f"  {m['role']}: {m['text'][:300]!r}" + (f"  (việc: {m['viec']})" if m.get("viec") else ""))
    if a.chay_lai:
        chay_lai(t, ct, a.chay_lai, a.bo_lich_su, a.model)
    return 0


if __name__ == "__main__":
    sys.exit(main())

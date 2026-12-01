"""
Kiểm tra / chuyển dữ liệu bị ghi NHẦM KỲ: trước bản sửa 01/12, "kỳ hiện tại" là tháng theo lịch, nên chốt số / cộng trừ
hôm 01/12 bị ghi vào kỳ 2026-12 thay vì 2026-11 (kỳ đang thu). Script chỉ chuyển CHỈ SỐ và KHOẢN CỘNG/TRỪ;
hóa đơn của kỳ sai thì chỉ báo ra (xóa và lập lại bằng tay cho chắc).

Chạy trong CloudShell (thư mục backend/):
  python3 scripts/chuyen_ky.py <tên đăng nhập>                       # chỉ xem, không sửa
  python3 scripts/chuyen_ky.py <tên đăng nhập> --tu 2026-12 --sang 2026-11 --lam-that
"""

from __future__ import annotations

import argparse
import json
import os
import sys

TABLE = os.environ.get("TABLE_NAME") or "phongtro-data"


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ten_dang_nhap")
    ap.add_argument("--tu", default="2026-12")
    ap.add_argument("--sang", default="2026-11")
    ap.add_argument("--lam-that", action="store_true", help="thật sự chuyển (mặc định chỉ liệt kê)")
    a = ap.parse_args()

    import boto3
    from boto3.dynamodb.conditions import Key

    t = boto3.resource("dynamodb", region_name="us-east-1").Table(TABLE)
    login = t.get_item(Key={"pk": f"LOGIN#{a.ten_dang_nhap.strip().lower()}", "sk": "-"}).get("Item")
    if not login:
        print("Không có tài khoản này")
        return 1
    ct = json.loads(login["data"])["ct"]
    pk = f"CT#{ct}"

    def ds(tien_to: str) -> list[dict]:
        return t.query(KeyConditionExpression=Key("pk").eq(pk) & Key("sk").begins_with(tien_to))["Items"]

    chi_so, dc, hd = ds(f"CHISO#{a.tu}#"), ds(f"DC#{a.tu}#"), ds(f"HD#{a.tu}#")
    print(f"Kỳ {a.tu}: {len(chi_so)} chỉ số, {len(dc)} khoản cộng/trừ, {len(hd)} hóa đơn")
    for it in chi_so + dc:
        print("  -", it["sk"], json.loads(it["data"]).get("gia_tri", json.loads(it["data"]).get("so_tien")))
    for it in hd:
        h = json.loads(it["data"])
        print(f"  ! hóa đơn {h['phong']} {a.tu} {h['ma_hd']} tổng {h['tong']} đã thu {h['da_thu']} — KHÔNG tự chuyển")
    if not a.lam_that:
        print("\n(Chỉ xem. Thêm --lam-that để chuyển chỉ số và khoản cộng/trừ sang", a.sang + ")")
        return 0
    for it in chi_so + dc:
        moi_sk = it["sk"].replace(f"#{a.tu}#", f"#{a.sang}#", 1)
        if t.get_item(Key={"pk": pk, "sk": moi_sk}).get("Item"):
            print("  BỎ QUA (kỳ", a.sang, "đã có):", moi_sk)
            continue
        d = json.loads(it["data"])
        d["ky"] = a.sang
        t.put_item(Item={"pk": pk, "sk": moi_sk, "data": json.dumps(d, ensure_ascii=False)})
        t.delete_item(Key={"pk": pk, "sk": it["sk"]})
        print("  đã chuyển:", it["sk"], "→", moi_sk)
    return 0


if __name__ == "__main__":
    sys.exit(main())

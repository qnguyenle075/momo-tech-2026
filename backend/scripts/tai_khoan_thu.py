"""
Tạo hoặc làm mới tài khoản thử nghiệm (cho giám khảo / để test). Chạy trong AWS CloudShell:

    cd ~/momo-tech-2026/backend
    TABLE_NAME=phongtro-data python3 scripts/tai_khoan_thu.py --ten giamkhao1 --kich-ban day_du

Kịch bản: `day_du` (nhà trọ đang chạy, đủ dữ liệu để thử mọi chức năng, nên dùng cho giám khảo),
`co_du_lieu` (6 phòng, 2 kỳ), `trong` (nhà trọ trống).

- Tên chưa có: tạo tài khoản, điền dữ liệu theo kịch bản, in mật khẩu (CHỈ in một lần).
- Tên đã có: xóa sạch dữ liệu nhà trọ rồi điền lại theo kịch bản, mật khẩu giữ nguyên.
  Chỉ làm mới được tài khoản thử nghiệm; tài khoản thật bị từ chối.
- Chỉ cần thư viện chuẩn + boto3 (CloudShell có sẵn). Không chạy sau 23:59 ngày 03/12/2026.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding="utf-8")  # console Windows mặc định cp1252

from app import seed  # noqa: E402
from app.seed import KICH_BAN, tao_tai_khoan_thu  # noqa: E402
from app.service import LoiNghiepVu, Service  # noqa: E402
from app.store import DynamoStore, Store  # noqa: E402


def main(argv: list[str] | None = None, store: Store | None = None) -> int:
    ap = argparse.ArgumentParser(description="Tạo / làm mới tài khoản thử nghiệm")
    ap.add_argument("--ten", required=True, help="tên đăng nhập, ví dụ giamkhao1")
    ap.add_argument("--kich-ban", required=True, choices=sorted(KICH_BAN))
    a = ap.parse_args(argv)
    if store is None:
        table = os.environ.get("TABLE_NAME")
        if not table:
            print("Chưa đặt TABLE_NAME (ví dụ TABLE_NAME=phongtro-data)", file=sys.stderr)
            return 2
        store = DynamoStore(table)
    seed.bao_tien_do = lambda s: print(s, flush=True)
    print(f"Đang dựng dữ liệu kịch bản {a.kich_ban} (DynamoDB, khoảng 1 phút; đừng tắt)...", flush=True)
    try:
        r = tao_tai_khoan_thu(Service(store), a.ten, a.kich_ban)
    except LoiNghiepVu as e:
        print(f"Lỗi: {e}", file=sys.stderr)
        return 1
    print(f"Tên đăng nhập: {r['ten_dang_nhap']}  ·  kịch bản: {a.kich_ban}")
    if r["lam_moi"]:
        print("Đã làm mới dữ liệu, mật khẩu giữ nguyên.")
    else:
        print(f"Mật khẩu: {r['mat_khau']}")
        print("Chép mật khẩu này vào hướng dẫn, không lưu vào repo.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

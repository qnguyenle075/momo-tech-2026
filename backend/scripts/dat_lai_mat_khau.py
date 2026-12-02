"""
Đội đặt lại mật khẩu khi chủ trọ mất CẢ mật khẩu lẫn mã khôi phục. Chạy trong AWS CloudShell:

    cd backend
    TABLE_NAME=phongtro-data python3 scripts/dat_lai_mat_khau.py --ten <tên đăng nhập>

- In mật khẩu tạm và mã khôi phục mới (chỉ in một lần); các phiên đăng nhập cũ hết hiệu lực.
- Chỉ làm khi đã xác minh đúng chủ trọ (ví dụ qua kênh liên hệ đã biết). Không dùng cho tài khoản thử nghiệm.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding="utf-8")

from app.seed import tao_mat_khau  # noqa: E402
from app.service import LoiNghiepVu, Service  # noqa: E402
from app.store import DynamoStore, Store  # noqa: E402


def main(argv: list[str] | None = None, store: Store | None = None) -> int:
    ap = argparse.ArgumentParser(description="Đặt lại mật khẩu cho một tài khoản chủ trọ")
    ap.add_argument("--ten", required=True, help="tên đăng nhập")
    a = ap.parse_args(argv)
    if store is None:
        table = os.environ.get("TABLE_NAME")
        if not table:
            print("Chưa đặt TABLE_NAME (ví dụ TABLE_NAME=phongtro-data)", file=sys.stderr)
            return 2
        store = DynamoStore(table)
    svc = Service(store)
    ten = a.ten.strip().lower()
    rec = svc.tai_khoan(ten)
    if rec is None:
        print(f"Lỗi: không có tài khoản {ten}", file=sys.stderr)
        return 1
    if svc.profile(rec["ct"]).get("thu_nghiem"):
        print("Lỗi: tài khoản thử nghiệm, làm mới bằng scripts/tai_khoan_thu.py", file=sys.stderr)
        return 1
    try:
        mk = tao_mat_khau()
        svc._dat_mat_khau(ten, rec, mk)
        ma = svc.tao_ma_khoi_phuc(ten)
    except LoiNghiepVu as e:
        print(f"Lỗi: {e}", file=sys.stderr)
        return 1
    print(f"Tên đăng nhập: {ten}")
    print(f"Mật khẩu tạm: {mk}   (chủ trọ đăng nhập rồi đổi ở Cài đặt)")
    print(f"Mã khôi phục mới: {ma}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Kỳ thu tiền dạng YYYY-MM, theo giờ Việt Nam."""

from __future__ import annotations

import calendar
import re
from datetime import datetime, timedelta, timezone

VN = timezone(timedelta(hours=7))
_KY = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def now_vn() -> datetime:
    return datetime.now(VN)


# Chủ trọ chốt số và thu tiền CUỐI tháng hoặc ĐẦU tháng sau cho tháng vừa qua (30/11 hay 01/12 đều là thu tiền
# tháng 11). Ngày 1..NGAY_CUOI_THU_KY_TRUOC của tháng vẫn thuộc kỳ tháng TRƯỚC; từ ngày sau đó là kỳ tháng này.
NGAY_CUOI_THU_KY_TRUOC = 15


def ky_thu(dt: datetime) -> str:
    """Kỳ đang chốt số / thu tiền tại thời điểm dt: 01/12 → 2026-11; 20/11 → 2026-11; 30/11 → 2026-11."""
    k = ky_cua(dt)
    return ky_truoc(k) if dt.day <= NGAY_CUOI_THU_KY_TRUOC else k


def ky_cua(dt: datetime) -> str:
    return f"{dt.year:04d}-{dt.month:02d}"


def hop_le(ky: str) -> bool:
    return bool(_KY.match(ky or ""))


def ky_truoc(ky: str) -> str:
    y, m = map(int, ky.split("-"))
    y, m = (y - 1, 12) if m == 1 else (y, m - 1)
    return f"{y:04d}-{m:02d}"


def so_ngay(ky: str) -> int:
    y, m = map(int, ky.split("-"))
    return calendar.monthrange(y, m)[1]


def ten_ky(ky: str) -> str:
    y, m = ky.split("-")
    return f"tháng {int(m)}/{y}"


def ky_sau(ky: str) -> str:
    y, m = map(int, ky.split("-"))
    y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return f"{y:04d}-{m:02d}"

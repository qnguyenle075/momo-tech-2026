"""Mật khẩu (PBKDF2) và token đăng nhập ký HMAC. Không cần thư viện ngoài."""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import time

from . import config


def hash_mat_khau(pw: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 120_000).hex()
    return f"{salt}${h}"


def kiem_tra_mat_khau(pw: str, stored: str) -> bool:
    salt, _, _ = stored.partition("$")
    return hmac.compare_digest(hash_mat_khau(pw, salt), stored)


def _sig(payload: str) -> str:
    mac = hmac.new(config.AUTH_SECRET.encode(), payload.encode(), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(mac).decode().rstrip("=")


TTL_TOKEN = 14 * 24 * 3600
# Mã khôi phục: 12 ký tự, bỏ ký tự dễ nhầm khi chép tay (0/O, 1/I/L), in thành 3 nhóm XXXX-XXXX-XXXX
_CHU_MA = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


def tao_ma_khoi_phuc() -> str:
    ma = "".join(secrets.choice(_CHU_MA) for _ in range(12))
    return f"{ma[:4]}-{ma[4:8]}-{ma[8:]}"


def chuan_hoa_ma(ma: str) -> str:
    """Bỏ gạch, khoảng trắng, viết hoa: chủ trọ gõ "abcd efgh jkmn" hay "ABCD-EFGH-JKMN" đều được."""
    return "".join(c for c in str(ma or "").upper() if c.isalnum())


def tao_token(ct: str, ttl_giay: int = TTL_TOKEN) -> str:
    payload = f"{ct}.{int(time.time()) + ttl_giay}"
    return f"{payload}.{_sig(payload)}"


def luc_cap_token(token: str) -> int:
    """Thời điểm cấp token (giây) = hạn - TTL; dùng để bỏ các phiên cấp TRƯỚC lần đổi mật khẩu."""
    return int(token.split(".")[1]) - TTL_TOKEN


def doc_token(token: str | None) -> str | None:
    if not token or token.count(".") != 2:
        return None
    ct, exp, sig = token.split(".")
    if not hmac.compare_digest(_sig(f"{ct}.{exp}"), sig):
        return None
    if not exp.isdigit() or int(exp) < time.time():
        return None
    return ct

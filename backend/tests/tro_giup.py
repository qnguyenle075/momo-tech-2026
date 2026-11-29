"""Hàm gọi API dùng chung cho các test."""

import json
import uuid


def call(app, method, path, body=None, token=None, q=None, headers=None):
    h = dict(headers or {})
    if token:
        h["Authorization"] = f"Bearer {token}"
    r = app.handle({
        "requestContext": {"http": {"method": method}}, "rawPath": path, "headers": h,
        "queryStringParameters": q, "body": json.dumps(body) if body is not None else None,
    })
    return r["statusCode"], json.loads(r["body"])


def tai_khoan_thu(app, kich_ban="co_du_lieu"):
    """Tạo tài khoản thử nghiệm (tên ngẫu nhiên) rồi đăng nhập, trả token."""
    from app.seed import tao_tai_khoan_thu

    ten = f"thu_{uuid.uuid4().hex[:8]}"
    r = tao_tai_khoan_thu(app.svc, ten, kich_ban)
    st, d = call(app, "POST", "/api/dang-nhap", {"ten_dang_nhap": ten, "mat_khau": r["mat_khau"]})
    assert st == 200, d
    return d["token"]


def duyet_het(app, tok):
    _, s = call(app, "GET", "/api/state", token=tok)
    for n in s["ban_nhap"]:
        st, d = call(app, "POST", f"/api/nhap/{n['id']}/duyet", token=tok)
        assert st == 200, d

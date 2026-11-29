"""Hàm gọi API dùng chung cho các test."""

import json


def call(app, method, path, body=None, token=None, q=None, headers=None):
    h = dict(headers or {})
    if token:
        h["Authorization"] = f"Bearer {token}"
    r = app.handle({
        "requestContext": {"http": {"method": method}}, "rawPath": path, "headers": h,
        "queryStringParameters": q, "body": json.dumps(body) if body is not None else None,
    })
    return r["statusCode"], json.loads(r["body"])


def demo(app):
    st, d = call(app, "POST", "/api/demo/start")
    assert st == 200
    return d["token"]


def duyet_het(app, tok):
    _, s = call(app, "GET", "/api/state", token=tok)
    for n in s["ban_nhap"]:
        st, d = call(app, "POST", f"/api/nhap/{n['id']}/duyet", token=tok)
        assert st == 200, d

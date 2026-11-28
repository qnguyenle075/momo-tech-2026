"""Ảnh trên S3: presigned URL để trình duyệt tải lên trực tiếp, và đọc ảnh cho mô hình thị giác."""

from __future__ import annotations

import uuid

from . import config

DINH_DANG = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
FMT = {"jpg": "jpeg", "jpeg": "jpeg", "png": "png", "webp": "webp"}
MAX_BYTES = 4 * 1024 * 1024


def _s3():
    import boto3

    return boto3.client("s3", region_name=config.REGION)


def tao_key(ct: str, thu_muc: str, content_type: str) -> str:
    ext = DINH_DANG.get(content_type)
    if not ext:
        raise ValueError("Chỉ nhận ảnh JPEG, PNG hoặc WEBP")
    return f"{ct}/{thu_muc}/{uuid.uuid4().hex}.{ext}"


def link_tai_len(key: str, content_type: str) -> str:
    return _s3().generate_presigned_url(
        "put_object", Params={"Bucket": config.BUCKET_NAME, "Key": key, "ContentType": content_type}, ExpiresIn=300
    )


def link_xem(key: str) -> str:
    return _s3().generate_presigned_url("get_object", Params={"Bucket": config.BUCKET_NAME, "Key": key}, ExpiresIn=3600)


def ghi_bytes(key: str, data: bytes) -> None:
    _s3().put_object(Bucket=config.BUCKET_NAME, Key=key, Body=data, ContentType="image/jpeg")


def doc_bytes(key: str) -> tuple[bytes, str]:
    o = _s3().get_object(Bucket=config.BUCKET_NAME, Key=key)
    if o["ContentLength"] > MAX_BYTES:
        raise ValueError("Ảnh quá lớn (tối đa 4 MB)")
    return o["Body"].read(), FMT[key.rsplit(".", 1)[-1].lower()]

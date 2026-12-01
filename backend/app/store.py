"""
Lưu trữ key-value trên DynamoDB (một bảng, khóa pk/sk). Dữ liệu nghiệp vụ lưu thành chuỗi JSON
trong thuộc tính `data` để tránh rắc rối kiểu Decimal. Bộ đếm (chi phí AI, quota) là thuộc tính số
riêng để cộng dồn nguyên tử bằng ADD.

MemoryStore dùng cho test và chạy local.
"""

from __future__ import annotations

import copy
import json
from typing import Any, Protocol


class Store(Protocol):
    def get(self, pk: str, sk: str) -> dict | None: ...
    def put(self, pk: str, sk: str, data: dict) -> None: ...
    def put_if_absent(self, pk: str, sk: str, data: dict) -> bool: ...
    def delete(self, pk: str, sk: str) -> None: ...
    def query(self, pk: str, prefix: str = "") -> list[dict]: ...
    def keys(self, pk: str) -> list[str]: ...
    def items(self, pk: str) -> list[tuple[str, dict]]: ...
    def incr(self, pk: str, sk: str, fields: dict[str, int]) -> dict[str, int]: ...
    def counters(self, pk: str, sk: str) -> dict[str, int]: ...


class MemoryStore:
    def __init__(self) -> None:
        self._d: dict[tuple[str, str], dict] = {}
        self._c: dict[tuple[str, str], dict[str, int]] = {}

    def get(self, pk, sk):
        v = self._d.get((pk, sk))
        return copy.deepcopy(v) if v is not None else None

    def put(self, pk, sk, data):
        json.dumps(data)  # bảo đảm serialize được như trên DynamoDB
        self._d[(pk, sk)] = copy.deepcopy(data)

    def put_if_absent(self, pk, sk, data):
        if (pk, sk) in self._d:
            return False
        self.put(pk, sk, data)
        return True

    def delete(self, pk, sk):
        self._d.pop((pk, sk), None)
        self._c.pop((pk, sk), None)

    def keys(self, pk):
        return sorted({s for (p, s) in [*self._d, *self._c] if p == pk})

    def items(self, pk):
        return [(s, copy.deepcopy(v)) for (p, s), v in sorted(self._d.items()) if p == pk]

    def sao(self) -> "MemoryStore":
        """Bản sao độc lập (dùng để thử áp các bản nháp mà không đụng dữ liệu thật)."""
        m = MemoryStore()
        m._d = copy.deepcopy(self._d)
        return m

    def query(self, pk, prefix=""):
        return [
            copy.deepcopy(v)
            for (p, s), v in sorted(self._d.items())
            if p == pk and s.startswith(prefix)
        ]

    def incr(self, pk, sk, fields):
        cur = self._c.setdefault((pk, sk), {})
        for k, v in fields.items():
            cur[k] = cur.get(k, 0) + v
        return dict(cur)

    def counters(self, pk, sk):
        return dict(self._c.get((pk, sk), {}))


class DynamoStore:
    def __init__(self, table_name: str) -> None:
        import boto3

        self._t = boto3.resource("dynamodb").Table(table_name)

    @staticmethod
    def _load(item: dict[str, Any] | None) -> dict | None:
        return json.loads(item["data"]) if item and "data" in item else None

    def get(self, pk, sk):
        return self._load(self._t.get_item(Key={"pk": pk, "sk": sk}).get("Item"))

    def put(self, pk, sk, data):
        self._t.put_item(Item={"pk": pk, "sk": sk, "data": json.dumps(data, ensure_ascii=False)})

    def put_if_absent(self, pk, sk, data):
        from botocore.exceptions import ClientError

        try:
            self._t.put_item(
                Item={"pk": pk, "sk": sk, "data": json.dumps(data, ensure_ascii=False)},
                ConditionExpression="attribute_not_exists(pk)",
            )
            return True
        except ClientError as e:
            if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
                return False
            raise

    def delete(self, pk, sk):
        self._t.delete_item(Key={"pk": pk, "sk": sk})

    def query(self, pk, prefix=""):
        from boto3.dynamodb.conditions import Key

        cond = Key("pk").eq(pk)
        if prefix:
            cond = cond & Key("sk").begins_with(prefix)
        out, kw = [], {"KeyConditionExpression": cond}
        while True:
            r = self._t.query(**kw)
            out += [d for d in (self._load(i) for i in r["Items"]) if d is not None]
            if "LastEvaluatedKey" not in r:
                return out
            kw["ExclusiveStartKey"] = r["LastEvaluatedKey"]

    def items(self, pk):
        from boto3.dynamodb.conditions import Key

        out, kw = [], {"KeyConditionExpression": Key("pk").eq(pk)}
        while True:
            r = self._t.query(**kw)
            out += [(i["sk"], d) for i in r["Items"] if (d := self._load(i)) is not None]
            if "LastEvaluatedKey" not in r:
                return out
            kw["ExclusiveStartKey"] = r["LastEvaluatedKey"]

    def keys(self, pk):
        from boto3.dynamodb.conditions import Key

        out, kw = [], {"KeyConditionExpression": Key("pk").eq(pk), "ProjectionExpression": "sk"}
        while True:
            r = self._t.query(**kw)
            out += [i["sk"] for i in r["Items"]]
            if "LastEvaluatedKey" not in r:
                return out
            kw["ExclusiveStartKey"] = r["LastEvaluatedKey"]

    def incr(self, pk, sk, fields):
        names = {f"#f{i}": k for i, k in enumerate(fields)}
        values = {f":v{i}": v for i, v in enumerate(fields.values())}
        expr = "ADD " + ", ".join(f"#f{i} :v{i}" for i in range(len(fields)))
        r = self._t.update_item(
            Key={"pk": pk, "sk": sk},
            UpdateExpression=expr,
            ExpressionAttributeNames=names,
            ExpressionAttributeValues=values,
            ReturnValues="ALL_NEW",
        )
        return {k: int(v) for k, v in r["Attributes"].items() if k not in ("pk", "sk", "data")}

    def counters(self, pk, sk):
        item = self._t.get_item(Key={"pk": pk, "sk": sk}).get("Item") or {}
        return {k: int(v) for k, v in item.items() if k not in ("pk", "sk", "data")}

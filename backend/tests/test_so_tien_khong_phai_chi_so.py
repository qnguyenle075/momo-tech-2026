"""Lỗi thật 01/12/2026: "tạo 1 hóa đơn 10k cho phòng 1" → mô hình ghi chỉ số điện P1 = 10."""

import pytest

from app.agent import la_so_tien_khong_phai_chi_so
from tests.fakes import goi_tool, tra_loi
from tests.tro_giup import call, tai_khoan_thu


@pytest.mark.parametrize("cau,so", [("tạo 1 hóa đơn 10k cho phòng 1", 10), ("thu phòng 2 500k", 500), ("p3 đưa 2tr", 2)])
def test_so_tien(cau, so):
    assert la_so_tien_khong_phai_chi_so(cau, so)


@pytest.mark.parametrize("cau,so", [("điện phòng 1 là 1500", 1500), ("phòng 3 điện 11718", 11718),
                                    ("nước phòng 2 20 khối", 20), ("phòng 1 số mới 1450", 1450)])
def test_chi_so_that(cau, so):
    assert not la_so_tien_khong_phai_chi_so(cau, so)


def test_tro_ly_khong_ghi_so_tien_lam_chi_so(ctx):
    app, bedrock = ctx
    tok = tai_khoan_thu(app)
    bedrock.them(goi_tool("ghi_chi_so", {"phong": "P1", "loai": "dien", "gia_tri": 10}),
                 tra_loi("Hóa đơn do hệ thống tính từ bảng giá, em không lập được hóa đơn 10.000đ riêng ạ."))
    st, r = call(app, "POST", "/api/chat", {"text": "tạo 1 hóa đơn 10k cho phòng 1"}, tok)
    assert st == 200 and r["ban_nhap"] == []
    res = bedrock.calls[0 if len(bedrock.calls) == 1 else -1]["messages"][-1]["content"][0]["toolResult"]
    assert res["status"] == "error" and "SỐ TIỀN" in str(res)

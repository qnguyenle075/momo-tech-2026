import io
from pathlib import Path

import pytest
from PIL import Image

from app.ai import AI
from app.store import MemoryStore
from app.vision import cat_khung
from tests.fakes import FakeBedrock, anh_jpeg, doc_dong_ho, json_tra_ve

ANH_THAT = Path(__file__).resolve().parents[2] / "demo-data" / "benchmark" / "935789543_1465633455109664_4262830622914828719_n.jpg"


def _ai(*responses):
    fake = FakeBedrock(*responses)
    return AI(MemoryStore(), client=fake), fake


def test_hai_mo_hinh_khop_thi_nhan():
    ai, fake = _ai(*doc_dong_ho(11718))
    d = ai.doc_anh("ct", anh_jpeg())
    assert d["chi_so"] == 11718 and d["can_chup_lai"] is False and d["do_tin_cay"] >= 0.9
    # bước đọc ô nhận ảnh ĐÃ CẮT (khác ảnh gốc)
    assert fake.calls[1]["messages"][0]["content"][0]["image"]["source"]["bytes"] != anh_jpeg()


def test_hai_mo_hinh_lech_thi_chup_lai():
    ai, _ = _ai(*doc_dong_ho(11718, 72846))
    d = ai.doc_anh("ct", anh_jpeg())
    assert d["chi_so"] is None and d["can_chup_lai"] and "khác nhau" in d["ly_do_chup_lai"]


def test_khong_chac_thi_chup_lai():
    ai, _ = _ai(*doc_dong_ho(4124, chac_chan=False))
    d = ai.doc_anh("ct", anh_jpeg())
    assert d["chi_so"] is None and d["can_chup_lai"]


def test_o_do_khong_lan_vao_chi_so():
    """o_do được trả riêng; chỉ số chỉ ghép từ o_trang (lỗi thật: 801 bị đọc thành 8014)."""
    ai, _ = _ai(*doc_dong_ho(801))
    d = ai.doc_anh("ct", anh_jpeg())
    assert d["chi_so"] == 801 and all(c["o_do"] == ["5"] for c in d["chi_tiet_doc"])


def test_khong_phai_dong_ho_thi_chup_lai():
    ai, fake = _ai(json_tra_ve({"loai": "khac", "do_tin_cay": 0.2}))
    d = ai.doc_anh("ct", anh_jpeg())
    assert d["can_chup_lai"] and d["chi_so"] is None and len(fake.calls) == 1


def test_bien_lai_chi_mot_buoc():
    ai, fake = _ai(json_tra_ve({"loai": "bien_lai", "so_tien": 500000, "do_tin_cay": 0.9}))
    d = ai.doc_anh("ct", anh_jpeg())
    assert d["so_tien"] == 500000 and d["can_chup_lai"] is False and len(fake.calls) == 1


@pytest.mark.skipif(not ANH_THAT.exists(), reason="chưa có ảnh benchmark")
def test_cat_va_xoay_anh_that():
    data = ANH_THAT.read_bytes()
    goc = Image.open(io.BytesIO(data)).size
    crop = Image.open(io.BytesIO(cat_khung(data, [250, 260, 860, 330], 0)))
    assert crop.width >= 1400 and crop.height < crop.width  # dải chữ số nằm ngang, đã phóng to
    xoay = Image.open(io.BytesIO(cat_khung(data, None, 90)))  # không có khung: dùng cả ảnh, xoay 90°
    assert (xoay.width > xoay.height) == (goc[1] > goc[0])


def test_chuan_hoa_doc_anh():
    from app.ai import chuan_hoa_doc_anh

    assert chuan_hoa_doc_anh({"loai": "dong_ho_dien", "chi_so": 11718, "do_tin_cay": 0.95})["can_chup_lai"] is False
    d = chuan_hoa_doc_anh({"loai": "dong_ho_nuoc", "chi_so": None, "do_tin_cay": 0.9})
    assert d["can_chup_lai"] is True and d["ly_do_chup_lai"]
    d = chuan_hoa_doc_anh({"loai": "dong_ho_nuoc", "chi_so": 801, "do_tin_cay": 0.9, "can_chup_lai": True})
    assert d["chi_so"] is None  # mô hình tự báo mờ thì không dùng số
    assert chuan_hoa_doc_anh({"loai": "bien_lai", "so_tien": 500000, "do_tin_cay": 0.3})["can_chup_lai"] is False

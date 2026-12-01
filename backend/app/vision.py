"""
Đọc ảnh đồng hồ theo nhiều bước (benchmark ảnh thật 28/11 cho thấy đọc 1 lần trên cả ảnh rất hay sai:
mô hình đọc nhầm số trên tem kiểm định, bỏ sót chữ số, lẫn ô đỏ):

  1. ĐỊNH VỊ  — mô hình xác định loại ảnh, khung chứa dãy chữ số và góc xoay.
  2. CẮT      — code cắt đúng khung (có lề), xoay thẳng, phóng to, tăng tương phản.
  3. ĐỌC Ô    — HAI mô hình độc lập liệt kê TỪNG ô chữ số trắng / đỏ trên ảnh đã cắt.
                Code tự ghép ô trắng thành chỉ số → ô đỏ không thể lẫn vào.
  4. ĐỐI CHIẾU — hai kết quả khớp nhau mới chấp nhận; lệch hoặc không chắc → yêu cầu chụp lại.

Biên lai chỉ cần bước 1 (đọc trên cả ảnh).
"""

from __future__ import annotations

import io
from concurrent.futures import ThreadPoolExecutor
from typing import TYPE_CHECKING

from . import config

if TYPE_CHECKING:
    from .ai import AI

PROMPT_DINH_VI = """Bạn là công cụ xử lý ảnh cho chủ phòng trọ ở Việt Nam. Chỉ trả về MỘT đối tượng JSON:
{
  "loai": "dong_ho_dien" | "dong_ho_nuoc" | "bien_lai" | "khac",
  "khung_so": [x1, y1, x2, y2],
  "goc_xoay": 0 | 90 | 180 | 270,
  "nhan_phong": "<số phòng ghi trên nhãn dán cạnh đồng hồ, nếu có; null nếu không>",
  "so_tien": <với biên lai: số tiền chuyển, số nguyên VND; null nếu không>,
  "thoi_gian": "<với biên lai: thời gian giao dịch; null>",
  "noi_dung": "<với biên lai: nội dung chuyển khoản; null>",
  "ma_giao_dich": "<với biên lai: mã giao dịch; null>",
  "ngan_hang": "<với biên lai: ngân hàng hoặc ví; null>",
  "dau_hieu_bat_thuong": "<với biên lai: dấu hiệu chỉnh sửa, font lệch, số liệu mâu thuẫn; null nếu không>",
  "do_tin_cay": <0 đến 1>
}
- khung_so: CHỈ với đồng hồ. Hình chữ nhật bao quanh CỬA SỔ hiển thị dãy chữ số đang chạy (bộ đếm kWh / m3),
  toạ độ theo thang 0-1000 của chiều rộng (x) và chiều cao (y) ảnh. KHÔNG chọn tem kiểm định, số seri, nhãn dán.
  null nếu không phải đồng hồ.
- goc_xoay: cần xoay ảnh bao nhiêu độ THEO CHIỀU KIM ĐỒNG HỒ để dãy chữ số nằm ngang, đọc được từ trái sang phải."""

PROMPT_BIEN_LAI = """Ảnh là ảnh chụp màn hình biên lai / kết quả chuyển khoản ngân hàng hoặc ví điện tử ở Việt Nam.
Chỉ trả về MỘT đối tượng JSON:
{
  "la_bien_lai": true | false,
  "thanh_cong": true | false | null,
  "so_tien": <số tiền chuyển, số nguyên VND; null nếu không thấy>,
  "thoi_gian": "<thời gian giao dịch như ghi trên ảnh; null>",
  "noi_dung": "<nội dung / lời nhắn chuyển khoản, chép NGUYÊN VĂN; null>",
  "ten_nguoi_nhan": "<tên người / tài khoản nhận; null>",
  "so_tai_khoan_nhan": "<số tài khoản nhận như ghi trên ảnh, giữ cả dấu * nếu bị che; null>",
  "ngan_hang": "<ngân hàng hoặc ví; null>",
  "ma_giao_dich": "<mã giao dịch / mã tham chiếu; null>",
  "dau_hieu_bat_thuong": "<dấu hiệu chỉnh sửa: font hoặc cỡ chữ lệch, số bị đè, căn lề sai, số liệu mâu thuẫn; null nếu không thấy>"
}
- la_bien_lai: false nếu ảnh không phải biên lai chuyển tiền.
- thanh_cong: true nếu ảnh ghi giao dịch thành công; false nếu thất bại / đang xử lý; null nếu không rõ.
- Chỉ ghi những gì THẤY trên ảnh. Không đoán, không suy ra."""

PROMPT_DOC_O = """Ảnh là cận cảnh bộ đếm của một đồng hồ {ten} (đã cắt và xoay thẳng).
Hãy liệt kê TỪNG Ô chữ số của bộ đếm, từ trái sang phải. Chỉ trả về MỘT đối tượng JSON:
{{
  "o_trang": ["<chữ số>", ...],
  "o_do": ["<chữ số>", ...],
  "chac_chan": true | false,
  "ly_do": "<nếu không chắc: vì sao; null nếu chắc>"
}}
- o_trang: các ô chữ số trên nền TRẮNG hoặc ĐEN (phần nguyên). o_do: các ô có nền hoặc chữ màu ĐỎ (phần lẻ).
- Mỗi phần tử là MỘT chữ số "0"-"9". Liệt kê đủ mọi ô, kể cả số 0 ở đầu.
- Ô đang lật giữa hai số: ghi số NHỎ hơn.
- Bỏ qua mọi con số khác (tem, số seri, thông số kỹ thuật).
- Nếu có bất kỳ ô trắng nào không đọc chắc chắn: chac_chan = false. KHÔNG ĐƯỢC ĐOÁN."""


def _mo_anh(data: bytes):
    from PIL import Image, ImageOps

    im = Image.open(io.BytesIO(data))
    im = ImageOps.exif_transpose(im)
    return im.convert("RGB")


def cat_khung(data: bytes, khung, goc_xoay) -> bytes:
    """Cắt vùng bộ đếm (thêm lề vì khung mô hình trả về thường lệch), xoay thẳng, phóng to, tăng tương phản."""
    from PIL import Image, ImageOps

    im = _mo_anh(data)
    w, h = im.size
    try:
        x1, y1, x2, y2 = (float(v) / 1000 for v in khung)
        if not (0 <= x1 < x2 <= 1.0 and 0 <= y1 < y2 <= 1.0):
            raise ValueError
        bw, bh = x2 - x1, y2 - y1
        lx, ly = max(0.04, bw * 0.35), max(0.04, bh * 0.6)
        im = im.crop((int(max(0, x1 - lx) * w), int(max(0, y1 - ly) * h), int(min(1, x2 + lx) * w), int(min(1, y2 + ly) * h)))
    except (TypeError, ValueError):
        pass  # không có khung hợp lệ → dùng cả ảnh
    goc = int(goc_xoay or 0) % 360
    if goc in (90, 180, 270):
        im = im.rotate(-goc, expand=True)  # PIL xoay ngược chiều kim đồng hồ
    if im.width < 1400:
        tl = 1400 / im.width
        im = im.resize((1400, max(1, int(im.height * tl))), Image.LANCZOS)
    im = ImageOps.autocontrast(im, cutoff=1)
    out = io.BytesIO()
    im.save(out, "JPEG", quality=92)
    return out.getvalue()


def _doc_o(ai: "AI", ct: str, model: str, crop: bytes, loai: str) -> dict:
    from .ai import bo_the_suy_nghi, tach_json

    ten = "điện (kWh)" if loai == "dong_ho_dien" else "nước (m3)"
    r = ai.converse(
        ct, model,
        messages=[{"role": "user", "content": [
            {"image": {"format": "jpeg", "source": {"bytes": crop}}},
            {"text": PROMPT_DOC_O.format(ten=ten)},
        ]}],
        inferenceConfig={"maxTokens": 300, "temperature": 0},
    )
    text = "".join(c.get("text", "") for c in r["output"]["message"]["content"])
    d = tach_json(bo_the_suy_nghi(text)) or {}
    o_trang = [str(x).strip() for x in (d.get("o_trang") or [])]
    hop_le = bool(o_trang) and all(len(x) == 1 and x.isdigit() for x in o_trang)
    return {
        "model": model,
        "o_trang": o_trang,
        "o_do": d.get("o_do") or [],
        "chi_so": int("".join(o_trang)) if hop_le else None,
        "chac_chan": bool(d.get("chac_chan")) and hop_le,
        "ly_do": d.get("ly_do"),
    }


def doc_dong_ho(ai: "AI", ct: str, data: bytes, dinh_vi: dict, models: list[str] | None = None) -> dict:
    """
    Bước 2–4. Trả về dict cùng định dạng với ai.doc_anh.
    "_anh_cat" (bytes) = ảnh dải số đã cắt, để tầng trên lưu S3 và hiện cho chủ trọ xem khi duyệt.
    "goi_y" = các số mô hình đọc được (kể cả khi không chắc) để chủ trọ xác nhận nhanh.
    """
    try:
        crop = cat_khung(data, dinh_vi.get("khung_so"), dinh_vi.get("goc_xoay"))
    except Exception:  # ảnh hỏng / thiếu Pillow → không đọc bừa
        return {**dinh_vi, "chi_so": None, "can_chup_lai": True, "do_tin_cay": 0.0,
                "ly_do_chup_lai": "không xử lý được ảnh"}

    models = models or [m for m in (config.MODEL_VISION, config.MODEL_VISION_2) if m]

    def _an_toan(m: str) -> dict:
        try:
            return _doc_o(ai, ct, m, crop, dinh_vi["loai"])
        except Exception as e:  # một mô hình lỗi (vd API ngoài) → coi như không chắc, không làm sập yêu cầu
            from .ai import HetLuot, HetNganSach

            if isinstance(e, (HetLuot, HetNganSach)):
                raise
            return {"model": m, "o_trang": [], "o_do": [], "chi_so": None, "chac_chan": False,
                    "ly_do": f"mô hình lỗi: {str(e)[:80]}"}

    with ThreadPoolExecutor(max_workers=len(models)) as ex:
        ket_qua = list(ex.map(_an_toan, models))

    d = {**dinh_vi, "chi_tiet_doc": ket_qua, "_anh_cat": crop,
         "goi_y": sorted({k["chi_so"] for k in ket_qua if k["chi_so"] is not None})}
    khong_chac = [k for k in ket_qua if not k["chac_chan"] or k["chi_so"] is None]
    so = {k["chi_so"] for k in ket_qua}
    if khong_chac:
        ly_do = next((k["ly_do"] for k in khong_chac if k["ly_do"]), None)
        d.update(chi_so=None, can_chup_lai=True, do_tin_cay=0.0, ly_do_chup_lai=ly_do or "các chữ số không rõ")
    elif len(so) > 1:
        # Không ghi số vào lý do: các số nằm trong "goi_y" để tầng trên lọc bớt số vô lý trước khi hỏi chủ trọ
        d.update(chi_so=None, can_chup_lai=True, do_tin_cay=0.0, ly_do_chup_lai="hai lần đọc cho kết quả khác nhau")
    else:
        d.update(chi_so=so.pop(), can_chup_lai=False, do_tin_cay=0.95 if len(ket_qua) > 1 else 0.8,
                 ly_do_chup_lai=None)
    return d

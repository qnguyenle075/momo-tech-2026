"""Kiểm tra hợp lý chỉ số đồng hồ (B2). Trả về cảnh báo để AI hỏi lại chủ trọ."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Sequence


@dataclass(frozen=True)
class CanhBao:
    ma: str
    muc: Literal["loi", "canh_bao"]
    thong_diep: str


def kiem_tra_chi_so(
    cu: int,
    moi: int,
    lich_su_tieu_thu: Sequence[int] = (),
    *,
    he_so_tang: int = 2,
    nguong_tang_tuyet_doi: int = 20,
) -> list[CanhBao]:
    """
    lich_su_tieu_thu: lượng tiêu thụ các kỳ trước (vd 3 kỳ gần nhất).
    Tăng đột biến = tiêu thụ > he_so_tang × trung bình VÀ vượt trung bình ít nhất nguong_tang_tuyet_doi.
    """
    if moi < cu:
        return [
            CanhBao(
                "CHI_SO_GIAM",
                "loi",
                f"Chỉ số mới ({moi}) nhỏ hơn kỳ trước ({cu}): có thể đọc nhầm hoặc đồng hồ đã được thay.",
            )
        ]

    tieu_thu = moi - cu
    ket_qua: list[CanhBao] = []
    if tieu_thu == 0:
        ket_qua.append(
            CanhBao("KHONG_DOI", "canh_bao", "Chỉ số không đổi so với kỳ trước: phòng trống hay chụp nhầm ảnh cũ?")
        )

    lich_su = [x for x in lich_su_tieu_thu if x >= 0]
    if lich_su and tieu_thu > 0:
        tong, n = sum(lich_su), len(lich_su)
        # so sánh bằng số nguyên: tieu_thu > he_so × (tong / n)
        if tieu_thu * n > he_so_tang * tong and tieu_thu * n - tong >= nguong_tang_tuyet_doi * n:
            tb = round(tong / n)
            ket_qua.append(
                CanhBao(
                    "TANG_DOT_BIEN",
                    "canh_bao",
                    f"Tiêu thụ {tieu_thu} cao bất thường so với trung bình {tb} các kỳ trước.",
                )
            )
    return ket_qua

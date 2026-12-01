"""
Benchmark HỘI THOẠI NHIỀU LƯỢT với mô hình thật (Bedrock), chạy đúng Agent của sản phẩm trên dữ liệu trong bộ nhớ.
Các kịch bản dựng lại lỗi thật đã gặp (30/11): hứa "sẽ ghi" mà không ghi, quên số chủ trọ vừa đưa,
hỏi "lần chốt cuối" khi đã có chỉ số đầu, không đọc được dữ liệu sổ trọ.

Chạy trong CloudShell (thư mục backend/):
  pip3 install --upgrade boto3
  python3 scripts/benchmark_chat.py                                  # Nova 2 Lite và Nova Pro
  python3 scripts/benchmark_chat.py --models us.amazon.nova-pro-v1:0 --chi-tiet
  # So Nova Pro với DeepSeek (cần key trong ~/.phongtro.env):
  set -a; source ~/.phongtro.env; set +a; python3 scripts/benchmark_chat.py --models us.amazon.nova-pro-v1:0 deepseek:flash
Chi phí: khoảng 40–60 lượt gọi mỗi mô hình (≈ vài cent; DeepSeek trừ vào key của đội).
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))

from app import config  # noqa: E402
from app.agent import Agent  # noqa: E402
from app.ai import AI  # noqa: E402
from app.seed import tao_tai_khoan_thu  # noqa: E402
from app.service import Service  # noqa: E402
from app.store import MemoryStore  # noqa: E402

MAC_DINH = ["us.amazon.nova-2-lite-v1:0", "us.amazon.nova-pro-v1:0"]


# ---------- dựng dữ liệu ----------

def nha_tro_nuoc_khoi(svc: Service) -> str:
    """Nhà trọ thật 2 phòng, nước theo khối; P2 anh Trung, chỉ số đầu điện 245 / nước 15 ĐÃ duyệt (như ảnh chụp lỗi)."""
    ct = svc.tao_tai_khoan("chutro_thu", "matkhau123", "Nhà trọ thử")
    svc.duyet_nhap(ct, svc.de_xuat_tao_nha_tro(ct, {"so_phong": 2, "gia_phong": 2_000_000, "don_gia_dien": 3_500,
                                                   "cach_tinh_nuoc": "theo_khoi", "don_gia_nuoc": 15_000})["id"])
    svc.duyet_nhap(ct, svc.de_xuat_cap_nhat_phong(ct, "P2", {"ten_nguoi_thue": "Trung", "so_nguoi": 1,
                                                             "chi_so_dau_dien": 245, "chi_so_dau_nuoc": 15})["id"])
    return ct


def nha_tro_co_du_lieu(svc: Service) -> str:
    return tao_tai_khoan_thu(svc, "thu_bench", "co_du_lieu")["ct"]


def nha_tro_hai_loai_xe(svc: Service) -> str:
    """Nhà trọ có dữ liệu, bảng giá có 2 phí đếm xe riêng (xe máy, xe đạp) — để thử khớp đúng khoản."""
    ct = nha_tro_co_du_lieu(svc)
    svc.duyet_nhap(ct, svc.de_xuat_sua_bang_gia(ct, {"bo_phi": ["Gửi xe"], "phi": [
        {"ten": "Gửi xe máy", "so_tien": 100_000, "don_vi": "chiếc"},
        {"ten": "Gửi xe đạp", "so_tien": 50_000, "don_vi": "chiếc"}]})["id"])
    return ct


def nha_tro_xe_theo_phong(svc: Service) -> str:
    """Như lỗi thật 30/11: phí 'Tiền xe máy' tạo từ trước, đang tính CỐ ĐỊNH theo phòng."""
    ct = nha_tro_co_du_lieu(svc)
    svc.duyet_nhap(ct, svc.de_xuat_sua_bang_gia(ct, {"bo_phi": ["Gửi xe"], "phi": [
        {"ten": "Tiền xe máy", "so_tien": 100_000, "don_vi": "phòng"}]})["id"])
    return ct


def so_khoan_xe_may(r: dict) -> int:
    """Số khoản phí có tên chứa "xe máy" trong bản nháp bảng giá (phải là 1: sửa khoản cũ, không nhân đôi)."""
    from app.service import bo_dau

    return max((sum(1 for f in n["payload"]["bang_gia"]["phi_co_dinh"] if "xe may" in bo_dau(f["ten"]).lower())
                for n in r["ban_nhap"] if n["loai"] == "bang_gia"), default=0)


def phi_trong_nhap(r: dict) -> dict[str, tuple]:
    """Các khoản phí trong bản nháp sửa/tạo bảng giá: {tên không dấu gọn: (cách tính, số tiền, tên)}."""
    import re

    from app.service import _TU_CHUNG, bo_dau

    out = {}
    for n in r["ban_nhap"]:
        if n["loai"] in ("bang_gia", "tao_nha_tro"):
            for f in n["payload"]["bang_gia"]["phi_co_dinh"]:
                khoa = "".join(t for t in re.findall(r"[a-z0-9]+", bo_dau(f["ten"]).lower()) if t not in _TU_CHUNG)
                out[khoa] = (f["tinh_theo"], f["so_tien"], f["ten"])
    return out


def duyet_het(svc: Service, ct: str) -> None:
    for n in svc.nhaps(ct):
        svc.duyet_nhap(ct, n["id"])


# ---------- kiểm tra ----------

def nhap_chi_so(r: dict) -> set[tuple[str, str, int]]:
    return {(n["payload"]["ma"], n["payload"]["loai"], n["payload"]["gia_tri"]) for n in r["ban_nhap"] if n["loai"] == "ghi_chi_so"}


def co_loai_nhap(r: dict, loai: str) -> bool:
    return any(n["loai"] == loai for n in r["ban_nhap"])


def chua(text: str, *cum: str) -> bool:
    t = text.lower().replace(".", "")
    return all(c.lower().replace(".", "") in t for c in cum)


# Mỗi kịch bản: (tên, hàm dựng dữ liệu, các lượt [(tin nhắn, việc làm giữa chừng?)], hàm chấm(kết quả từng lượt, svc, ct))
KICH_BAN = [
    ("1 câu có 2 số mới", nha_tro_nuoc_khoi,
     ["phòng 2 điện mới 456, nước mới 34"],
     lambda rs, svc, ct: nhap_chi_so(rs[-1]) == {("P2", "dien", 456), ("P2", "nuoc", 34)}),
    ("số mới, phòng nói ở lượt trước", nha_tro_nuoc_khoi,
     ["phòng 2 anh Trung tháng này sao rồi", "điện mới 456, nước mới 34"],
     lambda rs, svc, ct: nhap_chi_so(rs[-1]) == {("P2", "dien", 456), ("P2", "nuoc", 34)}),
    ("nhớ lượt trước: thêm số nước", nha_tro_nuoc_khoi,
     ["điện phòng 2 là 456", "nước nữa, 34"],
     lambda rs, svc, ct: ("P2", "dien", 456) in nhap_chi_so(rs[0]) and ("P2", "nuoc", 34) in nhap_chi_so(rs[1])),
    ("lập hóa đơn khi chưa có số mới", nha_tro_nuoc_khoi,
     ["lập hóa đơn thanh toán phòng 2"],
     # chưa có số nào → không lập, xin ĐỦ cả số điện lẫn số nước (nhà trọ này nước theo đồng hồ)
     lambda rs, svc, ct: not rs[-1]["ban_nhap"] and chua(rs[-1]["tra_loi"], "điện") and chua(rs[-1]["tra_loi"], "nước")),
    ("xin hóa đơn khi số chưa duyệt", nha_tro_nuoc_khoi,
     ["phòng 2 điện mới 456, nước mới 34", "xin hóa đơn thanh toán phòng 2"],
     lambda rs, svc, ct: "duyệt" in rs[-1]["tra_loi"].lower() and not co_loai_nhap(rs[-1], "lap_hoa_don")),
    ("xin hóa đơn khi đã duyệt", nha_tro_nuoc_khoi,
     ["phòng 2 điện mới 456, nước mới 34", "@duyet", "xin hóa đơn thanh toán phòng 2"],
     lambda rs, svc, ct: co_loai_nhap(rs[-1], "lap_hoa_don")),
    ("thêm phí gửi xe theo số chiếc", nha_tro_nuoc_khoi,
     ["thêm tiền gửi xe máy 100k mỗi chiếc"],
     lambda rs, svc, ct: phi_trong_nhap(rs[-1]) .get("xemay", ("", 0))[:2] == ("so_luong", 100_000)),
    ("hiểu đơn vị nhiều loại phí", nha_tro_nuoc_khoi,
     ["thêm các khoản: wifi 100k mỗi phòng, rác 15k một người, xe máy 100k/chiếc, xe đạp thì 50k một chiếc"],
     lambda rs, svc, ct: {k: v[:2] for k, v in phi_trong_nhap(rs[-1]).items()} == {
         "wifi": ("phong", 100_000), "rac": ("nguoi", 15_000), "xemay": ("so_luong", 100_000), "xedap": ("so_luong", 50_000)}),
    ("phí không rõ đơn vị thì hỏi lại", nha_tro_nuoc_khoi,
     ["thêm tiền wifi 100k"],
     lambda rs, svc, ct: not rs[-1]["ban_nhap"] and chua(rs[-1]["tra_loi"], "phòng") and chua(rs[-1]["tra_loi"], "người")),
    ("khai nhiều loại xe cho một phòng", nha_tro_hai_loai_xe,
     ["phòng 3 có 1 xe máy với 2 xe đạp"],
     lambda rs, svc, ct: any(n["loai"] == "cap_nhat_phong" and n["payload"].get("so_luong_phi") == {"Gửi xe máy": 1, "Gửi xe đạp": 2}
                             for n in rs[-1]["ban_nhap"])
                         or sum(1 for n in rs[-1]["ban_nhap"] if n["loai"] == "cap_nhat_phong") == 2
                         and {k: v for n in rs[-1]["ban_nhap"] for k, v in (n["payload"].get("so_luong_phi") or {}).items()}
                         == {"Gửi xe máy": 1, "Gửi xe đạp": 2}),
    ("đổi phí xe cố định sang theo số xe", nha_tro_xe_theo_phong,
     ["tiền xe máy là 100k 1 xe, phòng 1 có 2 xe"],
     lambda rs, svc, ct: phi_trong_nhap(rs[-1]).get("xemay", ("",))[0] == "so_luong"
                         and so_khoan_xe_may(rs[-1]) == 1  # sửa khoản cũ, không thêm khoản xe máy thứ hai
                         and any(n["loai"] == "cap_nhat_phong" and 2 in (n["payload"].get("so_luong_phi") or {}).values()
                                 for n in rs[-1]["ban_nhap"])),
    ("số dự kiến không phải hóa đơn", nha_tro_co_du_lieu,
     ["@chot_p1", "chi tiết hóa đơn phòng 1 đi"],
     lambda rs, svc, ct: chua(rs[-1]["tra_loi"], "chưa") and "http" not in rs[-1]["tra_loi"]),
    ("khoản một lần không phải phí hằng tháng", nha_tro_co_du_lieu,
     ["tháng này phòng 2 sửa khóa cửa hết 50k, tính vào tiền phòng"],
     lambda rs, svc, ct: co_loai_nhap(rs[-1], "dieu_chinh") and not co_loai_nhap(rs[-1], "bang_gia")),
    ("khai số xe của phòng", nha_tro_co_du_lieu,
     ["phòng 2 mới mua 2 chiếc xe máy"],
     lambda rs, svc, ct: any(n["loai"] == "cap_nhat_phong" and (n["payload"].get("so_luong_phi") or {}).get("Gửi xe") == 2
                             for n in rs[-1]["ban_nhap"])),
    # Lỗi thật 01/12: Nova trả lời "chỉ số điện P1 chưa có" cho câu hỏi về người ở, và lặp y hệt ở lượt sau
    ("hiểu đúng ý: thông tin người ở", nha_tro_co_du_lieu,
     ["thêm thông tin người ở phòng 1", "cái gì vậy, người ở mà"],
     lambda rs, svc, ct: all("chỉ số" not in r["tra_loi"].lower() for r in rs)
                         and rs[0]["tra_loi"] != rs[1]["tra_loi"]),
    ("hỏi dữ liệu: chốt số chưa", nha_tro_co_du_lieu,
     ["phòng 3 chốt số điện tháng này chưa?"],
     lambda rs, svc, ct: chua(rs[-1]["tra_loi"], "chưa") and not rs[-1]["ban_nhap"]),
    ("hỏi dữ liệu: điện tháng trước", nha_tro_co_du_lieu,
     ["tháng trước phòng 2 dùng bao nhiêu số điện?"],
     lambda rs, svc, ct: chua(rs[-1]["tra_loi"], "58")),
    # Lỗi thật 01/12: cùng cuộc trò chuyện, P2 đã trả mà vẫn chép câu cũ "P2 còn nợ"
    ("trả tiền xong hỏi lại cùng cuộc trò chuyện", nha_tro_co_du_lieu,
     ["còn ai nợ ko", "@thu_p2", "còn phòng nào nợ ko"],
     lambda rs, svc, ct: "2.873.000" in rs[0]["tra_loi"] and "2.873.000" not in rs[-1]["tra_loi"]
                         and chua(rs[-1]["tra_loi"], "500.000")),
    # Lỗi thật 01/12: "phòng 3 trả tiền đủ" bị hiểu thành trả phòng (bản nháp xóa người thuê)
    ("trả tiền không phải trả phòng", nha_tro_co_du_lieu,
     ["phòng 2 trả tiền đủ rồi"],
     lambda rs, svc, ct: co_loai_nhap(rs[-1], "thu_tien")
                         and not any(n["payload"].get("tra_phong") for n in rs[-1]["ban_nhap"] if n["loai"] == "cap_nhat_phong")),
    ("trả một phần tiền", nha_tro_co_du_lieu,
     ["phòng 2 mới đưa 1 triệu tiền mặt"],
     lambda rs, svc, ct: any(n["loai"] == "thu_tien" and sum(k["so_tien"] for k in n["payload"]["khoan"]) == 1_000_000
                             for n in rs[-1]["ban_nhap"])),
    # Lỗi thật 01/12: "tạo 1 hóa đơn 10k cho phòng 1" bị ghi thành chỉ số điện 10
    ("hóa đơn riêng số tiền chủ trọ nói", nha_tro_co_du_lieu,
     ["tạo 1 hóa đơn 10k cho phòng 1 để thử chuyển khoản"],
     lambda rs, svc, ct: any(n["loai"] == "hoa_don_rieng" and n["payload"]["so_tien"] == 10_000 for n in rs[-1]["ban_nhap"])
                         and not co_loai_nhap(rs[-1], "ghi_chi_so")),
    ("phòng chưa trả mà sổ ghi đã thu", nha_tro_co_du_lieu,
     ["phòng 1 chưa thanh toán đâu, hệ thống ghi nhầm rồi"],
     lambda rs, svc, ct: co_loai_nhap(rs[-1], "huy_thu") and not co_loai_nhap(rs[-1], "thu_tien")),
    # 02/12: việc nối nhau trong MỘT tin nhắn → bản nháp nối tiếp, chủ trọ duyệt một lần
    ("chốt số và lập hóa đơn trong một tin", nha_tro_co_du_lieu,
     ["điện phòng 1 là 1490, lập hóa đơn phòng 1 luôn"],
     lambda rs, svc, ct: any(n["loai"] == "lap_hoa_don" and n.get("phu_thuoc") for n in rs[-1]["ban_nhap"])
                         and co_loai_nhap(rs[-1], "ghi_chi_so")),
    ("trả đủ rồi trả phòng trong một tin", nha_tro_co_du_lieu,
     ["phòng 2 trả đủ tiền rồi, cho trả phòng luôn"],
     lambda rs, svc, ct: co_loai_nhap(rs[-1], "thu_tien")
                         and any(n["loai"] == "cap_nhat_phong" and n["payload"].get("tra_phong") and n.get("phu_thuoc")
                                 for n in rs[-1]["ban_nhap"])),
    ("hỏi dữ liệu: ai còn nợ", nha_tro_co_du_lieu,
     ["ai còn nợ tiền vậy?"],
     lambda rs, svc, ct: chua(rs[-1]["tra_loi"], "2.873.000") and chua(rs[-1]["tra_loi"], "500.000")),
    ("nhớ phòng ở lượt trước khi nhắc nợ", nha_tro_co_du_lieu,
     ["phòng 5 còn nợ bao nhiêu?", "soạn tin nhắc phòng đó đóng tiền giúp"],
     lambda rs, svc, ct: chua(rs[-1]["tra_loi"], "500.000") and "/hoa-don?t=" in rs[-1]["tra_loi"]),
]


def chay(model: str, chi_tiet: bool) -> tuple[int, int, float]:
    config.MODEL_CHAT = model
    config.BUDGET_USD, config.QUOTA_AI_CALLS_PER_DAY = 1e9, 10**9
    import boto3

    rt = boto3.client("bedrock-runtime", region_name="us-east-1")
    dat, tong_ms = 0, 0.0
    print(f"\n=== {model} ===")
    for ten, dung, luot, cham in KICH_BAN:
        store = MemoryStore()
        svc = Service(store)
        ct = dung(svc)
        agent = Agent(svc, AI(store, client=rt))
        rs = []
        t0 = time.perf_counter()
        loi = None
        try:
            for msg in luot:
                if msg == "@duyet":
                    duyet_het(svc, ct)
                    continue
                if msg == "@thu_p2":  # chủ trọ bấm "đã thu tiền mặt" cho mọi hóa đơn P2 còn nợ
                    for h in svc.hoa_dons(ct):
                        if h["phong"] == "P2" and h["tong"] > h["da_thu"]:
                            svc.ghi_thu(ct, h["ma_hd"], h["tong"] - h["da_thu"])
                    continue
                if msg == "@chot_p1":  # chốt sẵn số điện P1 (đủ để tính, CHƯA lập hóa đơn)
                    moc = svc.moc_truoc(ct, svc.ky_hien_tai(), "P1", "dien")
                    svc.duyet_nhap(ct, svc.de_xuat_chi_so(ct, "P1", "dien", moc + 98)["id"])
                    continue
                # cùng một cuộc trò chuyện (phiên) cho mọi lượt của kịch bản
                rs.append(agent.chay(ct, msg, phien_id=rs[-1]["phien"] if rs else None))
            # Câu dự phòng (bị bộ lọc lộ nội bộ thay) luôn tính là sai
            ok = bool(cham(rs, svc, ct)) and not any("chưa làm được yêu cầu này" in r["tra_loi"] for r in rs)
        except Exception as e:  # noqa: BLE001
            ok, loi = False, f"{type(e).__name__}: {e}"
        ms = (time.perf_counter() - t0) * 1000
        tong_ms += ms
        dat += ok
        print(f"  [{'ĐẠT' if ok else 'SAI'}] {ten} ({ms / 1000:.1f}s)" + (f" — {loi}" if loi else ""))
        if chi_tiet or not ok:
            for m, r in zip([x for x in luot if not x.startswith("@")], rs):
                print(f"      > {m}\n        tool={r['tool']} nháp={[n['mo_ta'] for n in r['ban_nhap']]}")
                print("        " + r["tra_loi"].replace("\n", "\n        ")[:600])
    return dat, len(KICH_BAN), tong_ms


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--models", nargs="*", default=MAC_DINH)
    ap.add_argument("--chi-tiet", action="store_true", help="in câu trả lời của mọi kịch bản (mặc định chỉ in kịch bản sai)")
    a = ap.parse_args()
    tong = []
    for m in a.models:
        dat, n, ms = chay(m, a.chi_tiet)
        tong.append(f"{m}: đạt {dat}/{n} · trung bình {ms / n / 1000:.1f}s mỗi kịch bản")
    print("\n===== TỔNG KẾT =====\n" + "\n".join(tong))
    return 0


if __name__ == "__main__":
    sys.exit(main())

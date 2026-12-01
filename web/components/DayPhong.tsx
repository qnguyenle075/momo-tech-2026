"use client";

import { ChevronRight } from "lucide-react";
import Link from "next/link";
import { vnd } from "@/lib/format";
import { daChotDu, hoaDonKyNay } from "@/lib/nha-tro";
import type { State } from "@/lib/types";
import { ConDau, CongTo, PhongTag, cn } from "./ui";

/** Nhãn trạng thái ở cuối dòng: chỉ mang trạng thái (Ink). */
function Nhan({ chu, kieu }: { chu: string; kieu: "chua" | "cho" }) {
  return (
    <span
      className={cn(
        "inline-flex whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-semibold",
        kieu === "chua" ? "text-muc-2 ring-1 ring-inset ring-vach-dam" : "bg-mat-2 text-muc",
      )}
    >
      {chu}
    </span>
  );
}

/**
 * Sổ phòng kỳ đang thu: danh sách kẻ dòng, mở bằng một đường mực, mỗi phòng một dòng
 * (mã phòng, người thuê, chỉ số điện, tiền, nhãn trạng thái). Bấm một dòng để xem phòng.
 */
export default function DayPhong({ state }: { state: State }) {
  const no = new Map<string, number>();
  for (const h of state.hoa_don) if (h.tong > h.da_thu) no.set(h.phong, (no.get(h.phong) ?? 0) + h.tong - h.da_thu);

  return (
    <ul className="border-t border-muc">
      {/* tiêu đề cột: chữ thường một cỡ nhỏ hơn, không giãn chữ */}
      <li aria-hidden="true" className="hidden grid-cols-[2.75rem_minmax(0,1.4fr)_minmax(0,1fr)_minmax(0,1fr)_7.5rem_1rem] gap-x-4 border-b border-vach px-1 py-2 text-sm text-muc-3 sm:grid">
        <span>Phòng</span>
        <span>Người thuê</span>
        <span>Điện kỳ này</span>
        <span className="text-right">Tiền kỳ này</span>
        <span className="text-right">Trạng thái</span>
        <span />
      </li>
      {state.phong.map((p) => {
        const n = no.get(p.ma) ?? 0;
        const trong = !p.ten_nguoi_thue;
        const hd = hoaDonKyNay(state, p.ma);
        const du = daChotDu(state, p);
        const tien = hd ? hd.tong : p.du_kien?.tinh_duoc ? p.du_kien.tong! : null;
        return (
          <li key={p.ma} className="border-b border-vach">
            <Link
              href={`/app/phong/chi-tiet?ma=${p.ma}`}
              className="grid grid-cols-[2.5rem_minmax(0,1fr)_auto] items-center gap-x-4 gap-y-1 px-1 py-[1.15rem] transition-colors duration-[120ms] hover:bg-mat sm:grid-cols-[2.75rem_minmax(0,1.4fr)_minmax(0,1fr)_minmax(0,1fr)_7.5rem_1rem]"
            >
              <PhongTag ma={p.ma} />
              <span className="min-w-0">
                <span className={cn("block truncate", trong ? "text-muc-3" : "font-semibold")}>{p.ten_nguoi_thue || "Phòng trống"}</span>
                {!trong && <span className="text-[15px] text-muc-3">{p.so_nguoi} người</span>}
              </span>

              {/* chỉ số điện kỳ này; chưa chốt thì in mờ số kỳ trước */}
              <span className="col-start-2 text-[15px] sm:col-start-auto">
                {!trong &&
                  (p.chi_so.dien != null ? (
                    <CongTo so={p.chi_so.dien} nho />
                  ) : (
                    <span className="text-muc-3">
                      Kỳ trước <CongTo so={p.chi_so_truoc.dien} nho className="text-muc-3" />
                    </span>
                  ))}
              </span>

              <span className="col-start-2 text-[15px] sm:col-start-auto sm:text-right">
                {tien != null && <span className="font-semibold tabular-nums">{vnd(tien)}</span>}
                {tien != null && !hd && <span className="text-muc-3"> dự kiến</span>}
                {n > 0 && <span className="block text-muc-2">Còn nợ {vnd(n)}</span>}
              </span>

              <span className="col-start-3 row-start-1 justify-self-end sm:col-start-auto sm:row-start-auto">
                {trong ? null : hd ? (
                  <ConDau trangThai={hd.trang_thai} />
                ) : !du ? (
                  <Nhan chu={p.chi_so.dien == null ? "Chưa chốt" : "Thiếu số nước"} kieu="chua" />
                ) : (
                  <Nhan chu="Chưa lập" kieu="cho" />
                )}
              </span>
              <ChevronRight className="hidden h-4 w-4 text-muc-3 sm:block" aria-hidden="true" />
            </Link>
          </li>
        );
      })}
    </ul>
  );
}

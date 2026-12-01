"use client";

import Link from "next/link";
import { vnd } from "@/lib/format";
import { daChotDu, hoaDonKyNay } from "@/lib/nha-tro";
import type { State } from "@/lib/types";
import { CongTo, PhongTag, cn } from "./ui";

/** Dãy cửa phòng: mỗi phòng là một cánh cửa có biển số, mặt số công tơ kỳ này và tiền còn nợ. */
export default function DayPhong({ state }: { state: State }) {
  const no = new Map<string, number>();
  for (const h of state.hoa_don) if (h.tong > h.da_thu) no.set(h.phong, (no.get(h.phong) ?? 0) + h.tong - h.da_thu);

  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-3 xl:grid-cols-6">
      {state.phong.map((p) => {
        const n = no.get(p.ma) ?? 0;
        const trong = !p.ten_nguoi_thue;
        const hd = hoaDonKyNay(state, p.ma);
        return (
          <Link
            key={p.ma}
            href={`/app/phong/chi-tiet?ma=${p.ma}`}
            className={cn(
              "group relative flex min-h-48 flex-col items-center rounded-t-[10px] border-2 px-2 pb-3 pt-4 transition hover:-translate-y-0.5",
              trong ? "border-dashed border-vach bg-mat" : "border-muc bg-cua",
            )}
          >
            <PhongTag ma={p.ma} />
            <p className="mt-2 line-clamp-1 text-center text-sm font-medium">{p.ten_nguoi_thue || "Phòng trống"}</p>
            {!trong && <p className="text-xs text-muc-2">{p.so_nguoi} người</p>}
            <div className="mt-auto flex flex-col items-center gap-1.5 pt-3">
              {/* Chưa chốt: hiện số kỳ trước, mờ đi, để biết sắp tới cần đọc quanh số nào */}
              {!trong && <CongTo so={p.chi_so.dien ?? p.chi_so_truoc.dien} nho className={p.chi_so.dien == null ? "opacity-35" : ""} />}
              {!trong &&
                (hd ? (
                  // Đã lập hóa đơn kỳ này: hiện số tiền và trạng thái thu (khớp trang Hóa đơn)
                  <span className={cn("text-xs font-medium", hd.da_thu >= hd.tong ? "text-xanh" : "text-muc-2")}>
                    {vnd(hd.tong)}
                    <br />
                    {hd.da_thu >= hd.tong ? "Đã thu" : hd.da_thu > 0 ? "Thu một phần" : "Chưa thu"}
                  </span>
                ) : !daChotDu(state, p) ? (
                  <span className="text-xs font-medium text-vang">
                    {p.chi_so.dien == null ? "Chưa chốt" : "Còn thiếu số nước"}
                  </span>
                ) : p.du_kien?.tinh_duoc ? (
                  <span className="text-xs text-muc-2">Dự kiến {vnd(p.du_kien.tong!)}</span>
                ) : (
                  <span className="text-xs text-muc-2">Đã chốt đủ</span>
                ))}
              {n > 0 && <span className="font-bien text-lg font-bold leading-none text-dau">Nợ {vnd(n)}</span>}
            </div>
          </Link>
        );
      })}
    </div>
  );
}

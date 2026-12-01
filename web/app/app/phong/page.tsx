"use client";

import { ChevronRight, DoorOpen } from "lucide-react";
import Link from "next/link";
import { CongTo, Empty, PhongTag, TieuDe, cn } from "@/components/ui";
import { vnd } from "@/lib/format";
import { useNhaTro } from "@/lib/nha-tro";

export default function Phong() {
  const { state } = useNhaTro();
  const no = new Map<string, number>();
  for (const h of state.hoa_don) if (h.tong > h.da_thu) no.set(h.phong, (no.get(h.phong) ?? 0) + h.tong - h.da_thu);

  return (
    <>
      <TieuDe ten="Phòng" mo_ta={`${state.phong.filter((p) => p.ten_nguoi_thue).length}/${state.phong.length} phòng có người ở`} />
      {state.phong.length === 0 ? (
        <Empty icon={<DoorOpen className="h-6 w-6" />} title="Chưa có phòng">
          Nhắn{" "}
          <Link href="/app/tro-ly" className="font-medium text-bien-700 underline">
            Trợ lý
          </Link>
          , ví dụ “Nhà tôi có 8 phòng, 2tr5 một tháng, điện 3k5, nước 100k một người”.
        </Empty>
      ) : (
        // Mỗi phòng một thẻ giấy: mã phòng lớn, người ở, công tơ, tiền nợ; bấm vào là mở trang phòng
        <ul className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {state.phong.map((p) => {
            const n = no.get(p.ma) ?? 0;
            return (
              <li key={p.ma}>
                <Link href={`/app/phong/chi-tiet?ma=${p.ma}`} className="giay-cotton-phang nut-the flex h-full flex-col px-6 pb-5 pt-6">
                  <div className="flex items-start justify-between gap-3">
                    <PhongTag ma={p.ma} lon />
                    {n > 0 ? (
                      <span className="rounded-[6px] px-2 py-0.5 text-[15px] font-semibold tabular-nums ring-1 ring-inset ring-muc">Nợ {vnd(n)}</span>
                    ) : (
                      <span className="pt-1 text-[15px] text-muc-3">Không nợ</span>
                    )}
                  </div>
                  <p className={cn("mt-5 truncate text-xl", p.ten_nguoi_thue ? "font-semibold" : "text-muc-3")}>{p.ten_nguoi_thue || "Phòng trống"}</p>
                  <p className="mt-1 text-[15px] text-muc-2">
                    {p.ten_nguoi_thue ? `${p.so_nguoi} người` : "Chưa có người thuê"}
                    {p.gia_phong ? `, giá riêng ${vnd(p.gia_phong)}` : ""}
                  </p>
                  <div className="mt-5 flex items-center justify-between border-t border-vach pt-4">
                    <span className="text-[15px] text-muc-2">
                      Công tơ điện{" "}
                      {p.ten_nguoi_thue ? <CongTo so={p.chi_so.dien ?? p.chi_so_truoc.dien} nho className="ml-1 text-muc" /> : "–"}
                    </span>
                    <ChevronRight className="h-5 w-5 text-muc-3" aria-hidden="true" />
                  </div>
                </Link>
              </li>
            );
          })}
        </ul>
      )}
    </>
  );
}

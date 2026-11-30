"use client";

import { ChevronRight, DoorOpen } from "lucide-react";
import Link from "next/link";
import { CongTo, Empty, PhongTag, TieuDe } from "@/components/ui";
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
        <ul className="divide-y divide-stone-200 border-y-2 border-muc">
          {state.phong.map((p) => (
            <li key={p.ma}>
              <Link href={`/app/phong/chi-tiet?ma=${p.ma}`} className="flex flex-wrap items-center gap-x-4 gap-y-2 px-1 py-3 hover:bg-stone-50">
                <PhongTag ma={p.ma} />
                <span className="min-w-0 flex-1 basis-36">
                  <span className="block truncate font-medium">{p.ten_nguoi_thue || <span className="text-stone-500">Phòng trống</span>}</span>
                  <span className="text-sm text-stone-600">
                    {p.ten_nguoi_thue ? `${p.so_nguoi} người` : "—"}
                    {p.gia_phong ? ` · giá riêng ${vnd(p.gia_phong)}` : ""}
                  </span>
                </span>
                {p.ten_nguoi_thue && <CongTo so={p.chi_so.dien ?? p.chi_so_truoc.dien} nho />}
                <span className="w-28 text-right">
                  {(no.get(p.ma) ?? 0) > 0 ? (
                    <span className="font-bien text-lg font-bold text-dau">nợ {vnd(no.get(p.ma)!)}</span>
                  ) : (
                    <span className="text-sm text-stone-500">không nợ</span>
                  )}
                </span>
                <ChevronRight className="h-4 w-4 text-stone-400" />
              </Link>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

"use client";

import { ChevronRight, Receipt } from "lucide-react";
import Link from "next/link";
import { useMemo, useState } from "react";
import { ConDau, Empty, PhongTag, TieuDe, cn } from "@/components/ui";
import { tenKy, vnd } from "@/lib/format";
import { useNhaTro } from "@/lib/nha-tro";

export default function HoaDon() {
  const { state } = useNhaTro();
  const kys = useMemo(() => [...new Set(state.hoa_don.map((h) => h.ky))].sort().reverse(), [state.hoa_don]);
  const [chon, setChon] = useState<string | null>(null);
  const ky = chon && kys.includes(chon) ? chon : kys[0];

  if (!ky)
    return (
      <>
        <TieuDe ten="Hóa đơn" />
        <Empty icon={<Receipt className="h-6 w-6" />} title="Chưa có hóa đơn">
          Gửi ảnh công tơ các phòng cho{" "}
          <Link href="/app/tro-ly" className="font-medium text-bien-700 underline">
            Trợ lý
          </Link>
          , duyệt chỉ số, rồi nhắn “lập hóa đơn tháng này”.
        </Empty>
      </>
    );

  const ds = state.hoa_don.filter((h) => h.ky === ky).sort((a, b) => Number(a.phong.slice(1)) - Number(b.phong.slice(1)));
  const tong = ds.reduce((s, h) => s + h.tong, 0);
  const daThu = ds.reduce((s, h) => s + h.da_thu, 0);
  const tiLe = tong ? Math.round((daThu / tong) * 100) : 0;

  return (
    <>
      <TieuDe ten="Hóa đơn" mo_ta="Sổ thu tiền theo từng kỳ" />

      {/* Rãnh ép vào giấy, thẻ cotton chạy tới kỳ đang chọn (Coral) */}
      <div className="ranh inline-flex max-w-full gap-1 overflow-x-auto p-1">
        {kys.map((k) => (
          <button
            key={k}
            onClick={() => setChon(k)}
            className={cn("whitespace-nowrap rounded-[8px] px-3.5 py-1.5 text-sm font-medium", ky === k ? "nut-cotton text-in" : "text-muc-2 transition-colors duration-[120ms] hover:text-muc")}
          >
            {tenKy(k)}
          </button>
        ))}
      </div>

      <div className="mt-4 flex flex-wrap items-end justify-between gap-2">
        <p className="font-bien text-3xl font-semibold leading-none tabular-nums">
          {vnd(daThu)} <span className="text-xl text-muc-3">/ {vnd(tong)}</span>
        </p>
        <p className="text-sm text-muc-2">Đã thu {tiLe}%</p>
      </div>
      <div className="mt-2 h-2.5 overflow-hidden rounded-sm bg-vach">
        <div className="h-full bg-bien-700" style={{ width: `${tiLe}%` }} />
      </div>

      <ul className="mt-5 divide-y divide-vach border-y-2 border-muc">
        {ds.map((h) => (
          <li key={h.ma_hd}>
            <Link href={`/app/hoa-don/chi-tiet?ma=${h.ma_hd}`} className="flex items-center gap-3 px-1 py-3 hover:bg-mat">
              <PhongTag ma={h.phong} />
              <span className="min-w-0 flex-1">
                <span className="block truncate font-medium">{h.ten_nguoi_thue}</span>
                <span className="text-xs text-muc-3">{h.ma_hd}</span>
              </span>
              <span className="flex flex-col items-end gap-1">
                <span className="font-bien text-xl font-semibold leading-none tabular-nums">{vnd(h.tong)}</span>
                {h.trang_thai === "thu_mot_phan" && <span className="text-xs font-semibold text-muc-2">Còn {vnd(h.tong - h.da_thu)}</span>}
              </span>
              {/* bọc ngoài: lớp inline-block của con dấu đè lên "hidden" nên trước đây hiện 2 con dấu trên điện thoại */}
              <span className="hidden sm:block">
                <ConDau trangThai={h.trang_thai} className="w-28 text-center" />
              </span>
              <ChevronRight className="h-4 w-4 shrink-0 text-muc-3" />
            </Link>
            <div className="-mt-1 pb-2 pl-15 sm:hidden">
              <ConDau trangThai={h.trang_thai} />
            </div>
          </li>
        ))}
      </ul>
    </>
  );
}

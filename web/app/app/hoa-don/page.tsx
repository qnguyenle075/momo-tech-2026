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
      <div className="flex flex-1 flex-col">
        <TieuDe ten="Hóa đơn" />
        <div className="giay-cotton-phang grid flex-1 place-items-center">
        <Empty icon={<Receipt className="h-10 w-10" />} title="Chưa có hóa đơn">
          Gửi ảnh công tơ các phòng cho{" "}
          <Link href="/app/tro-ly" className="font-medium text-muc underline">
            Trợ lý
          </Link>
          , duyệt chỉ số, rồi nhắn “lập hóa đơn tháng này”.
        </Empty>
        </div>
      </div>
    );

  const ds = state.hoa_don.filter((h) => h.ky === ky).sort((a, b) => Number(a.phong.slice(1)) - Number(b.phong.slice(1)));
  const tong = ds.reduce((s, h) => s + h.tong, 0);
  const daThu = ds.reduce((s, h) => s + h.da_thu, 0);
  const tiLe = tong ? Math.round((daThu / tong) * 100) : 0;

  const dem = (t: string) => ds.filter((h) => h.trang_thai === t).length;

  return (
    <div className="flex flex-1 flex-col">
      <TieuDe ten="Hóa đơn" mo_ta="Sổ thu tiền theo từng kỳ">
        {/* Rãnh ép vào giấy, thẻ cotton chạy tới kỳ đang chọn (Coral) */}
        <div className="ranh inline-flex max-w-full gap-1 overflow-x-auto p-1">
          {kys.map((k) => (
            <button
              key={k}
              type="button"
              onClick={() => setChon(k)}
              className={cn("whitespace-nowrap rounded-[8px] px-4 py-2 text-[15px] font-medium", ky === k ? "nut-cotton text-in" : "text-muc-2 transition-colors duration-[120ms] hover:text-muc")}
            >
              {tenKy(k)}
            </button>
          ))}
        </div>
      </TieuDe>

      <div className="grid flex-1 grid-cols-1 items-start gap-6 xl:grid-cols-[minmax(0,1fr)_22rem]">
      {/* Tổng kết kỳ: bên phải trên màn rộng, lên đầu trên màn hẹp */}
      <aside className="giay-cotton-phang px-6 py-6 xl:sticky xl:top-10 xl:order-2">
        <h2 className="font-bien text-[1.75rem]">{tenKy(ky)}</h2>
        <p className="mt-4 font-bien text-[2.25rem] leading-none tabular-nums">{vnd(daThu)}</p>
        <p className="mt-1.5 text-[15px] text-muc-2">đã thu trên {vnd(tong)}</p>
        <div className="ranh mt-4 h-3 overflow-hidden rounded-full p-0" role="img" aria-label={`Đã thu ${tiLe}%`}>
          <div className="h-full origin-left rounded-full bg-muc" style={{ transform: `scaleX(${tiLe / 100})` }} />
        </div>
        <p className="mt-2 text-sm text-muc-2">Đã thu {tiLe}%</p>
        <dl className="mt-5 border-t border-vach pt-2 text-base">
          {([["da_thu", "Đã thu"], ["thu_mot_phan", "Thu một phần"], ["chua_thu", "Chưa thu"]] as const).map(([k, ten]) => (
            <div key={k} className="flex justify-between border-b border-vach py-2.5 last:border-b-0">
              <dt className="text-muc-2">{ten}</dt>
              <dd className="font-semibold tabular-nums">{dem(k)} phòng</dd>
            </div>
          ))}
        </dl>
      </aside>

      <section className="giay-cotton-phang min-w-0 px-4 pb-3 pt-6 sm:px-7">
      <h2 className="mb-4 font-bien text-[1.75rem]">Hóa đơn {tenKy(ky).toLowerCase()}</h2>
      <ul className="divide-y divide-vach border-t border-muc">
        {ds.map((h) => (
          <li key={h.ma_hd}>
            <Link href={`/app/hoa-don/chi-tiet?ma=${h.ma_hd}`} className="flex items-center gap-3 px-1 py-4 transition-colors duration-[120ms] hover:bg-mat">
              <PhongTag ma={h.phong} />
              <span className="min-w-0 flex-1">
                <span className="block truncate font-medium">{h.ten_nguoi_thue}</span>
                <span className="text-sm text-muc-3">{h.rieng ? `Hóa đơn riêng: ${h.mo_ta}, ${h.ma_hd}` : h.nguoi_cu ? `Người đã trả phòng, ${h.ma_hd}` : h.ma_hd}</span>
                {h.bien_lai_cho && h.trang_thai !== "da_thu" && (
                  <span className="block text-sm font-semibold">Đã gửi biên lai, chờ anh/chị duyệt</span>
                )}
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
      </section>
      </div>
    </div>
  );
}

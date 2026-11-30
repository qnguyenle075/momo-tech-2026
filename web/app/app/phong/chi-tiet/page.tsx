"use client";

import { ArrowLeft, ChevronRight, Phone } from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { ConDau, CongTo, PhongTag } from "@/components/ui";
import { tenKy, vnd } from "@/lib/format";
import { useNhaTro } from "@/lib/nha-tro";

function ChiTiet() {
  const ma = (useSearchParams().get("ma") || "").toUpperCase();
  const { state } = useNhaTro();
  const p = state.phong.find((x) => x.ma === ma);

  if (!p)
    return (
      <p className="py-10 text-stone-600">
        Không tìm thấy phòng.{" "}
        <Link href="/app/phong" className="text-bien-700 underline">
          Về danh sách
        </Link>
      </p>
    );

  const hds = state.hoa_don.filter((h) => h.phong === ma).sort((a, b) => b.ky.localeCompare(a.ky));
  const conNo = hds.reduce((s, h) => s + Math.max(0, h.tong - h.da_thu), 0);
  const giaPhong = p.gia_phong ?? (state.nha_tro.bang_gia?.gia_phong as number | undefined);
  // Lịch sử điện lấy từ dòng "Điện (cũ → mới)" của từng hóa đơn
  const dien = hds.map((h) => ({ ky: h.ky, dong: h.dong.find((d) => d.ma === "DIEN") })).filter((x) => x.dong);

  return (
    <>
      <Link href="/app/phong" className="mb-3 inline-flex items-center gap-1 text-sm text-stone-600 hover:text-muc">
        <ArrowLeft className="h-4 w-4" /> Phòng
      </Link>

      <div className="flex flex-wrap items-center gap-4 border-b-2 border-muc pb-4">
        <PhongTag ma={p.ma} lon />
        <div className="min-w-0 flex-1">
          <h1 className="font-bien text-4xl font-semibold leading-none">{p.ten_nguoi_thue || "Phòng trống"}</h1>
          <p className="mt-1 flex flex-wrap items-center gap-x-3 text-stone-600">
            {p.ten_nguoi_thue && <span>{p.so_nguoi} người</span>}
            {giaPhong != null && <span>{vnd(giaPhong)}/tháng{p.gia_phong ? " (giá riêng)" : ""}</span>}
            {p.sdt && (
              <a href={`tel:${p.sdt}`} className="inline-flex items-center gap-1 text-bien-700 underline">
                <Phone className="h-3.5 w-3.5" /> {p.sdt}
              </a>
            )}
          </p>
        </div>
        {conNo > 0 && <p className="font-bien text-3xl font-bold text-dau">nợ {vnd(conNo)}</p>}
      </div>

      <div className="mt-6 grid gap-8 lg:grid-cols-2">
        <section>
          <h2 className="font-bien text-2xl font-semibold">Công tơ điện</h2>
          <div className="mt-3 flex flex-wrap items-end gap-6">
            <div>
              <p className="mb-1 text-sm text-stone-600">Kỳ trước</p>
              <CongTo so={p.chi_so_truoc.dien} />
            </div>
            <div>
              <p className="mb-1 text-sm text-stone-600">{tenKy(state.ky_hien_tai)}</p>
              <CongTo so={p.chi_so.dien} />
            </div>
          </div>
          {p.chi_so.dien == null && p.ten_nguoi_thue && (
            <Link href="/app/chot-so" className="mt-3 inline-block font-medium text-bien-700 underline">
              Chốt số kỳ này
            </Link>
          )}
          {dien.length > 0 && (
            <table className="mt-5 w-full text-[15px]">
              <tbody>
                {dien.map((x) => (
                  <tr key={x.ky} className="border-b border-dashed border-stone-300">
                    <td className="py-2">{tenKy(x.ky)}</td>
                    <td className="py-2 text-stone-600">{x.dong!.mo_ta.replace(/^Điện\s*/, "")}</td>
                    <td className="whitespace-nowrap py-2 text-right tabular-nums">{x.dong!.so_luong} số</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>

        <section>
          <h2 className="font-bien text-2xl font-semibold">Hóa đơn</h2>
          {hds.length === 0 ? (
            <p className="mt-3 text-stone-600">Chưa có hóa đơn.</p>
          ) : (
            <ul className="mt-2 divide-y divide-stone-200 border-y border-stone-200">
              {hds.map((h) => (
                <li key={h.ma_hd}>
                  <Link href={`/app/hoa-don/chi-tiet?ma=${h.ma_hd}`} className="flex items-center gap-3 px-1 py-3 hover:bg-stone-50">
                    <span className="flex-1">{tenKy(h.ky)}</span>
                    <span className="font-bien text-xl font-semibold tabular-nums">{vnd(h.tong)}</span>
                    <ConDau trangThai={h.trang_thai} className="w-28 text-center" />
                    <ChevronRight className="h-4 w-4 text-stone-400" />
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </>
  );
}

export default function Page() {
  return (
    <Suspense>
      <ChiTiet />
    </Suspense>
  );
}

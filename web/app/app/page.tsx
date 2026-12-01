"use client";

import { ChevronRight } from "lucide-react";
import Link from "next/link";
import { useEffect } from "react";
import DayPhong from "@/components/DayPhong";
import { Stat, TieuDe } from "@/components/ui";
import { tenKy, vnd } from "@/lib/format";
import { tongHop, useNhaTro } from "@/lib/nha-tro";

export default function TongQuan() {
  const { state, taiLai } = useNhaTro();
  const t = tongHop(state);
  const ky = tenKy(state.ky_hien_tai).toLowerCase();

  // Mở Tổng quan là tải lại: hóa đơn / tiền về có thể vừa đổi ở trang khác hoặc máy khác
  useEffect(() => {
    void taiLai();
  }, [taiLai]);

  const viec = [
    t.chuaChot > 0 && { href: "/app/tro-ly", chu: `${t.chuaChot} phòng chưa chốt số ${ky} · gửi ảnh công tơ cho Trợ lý`, gap: true },
    t.choLap > 0 && { href: "/app/tro-ly", chu: `${t.choLap} phòng đã đủ số, chưa lập hóa đơn ${ky}`, gap: true },
    t.soNhap > 0 && { href: "/app/duyet", chu: `${t.soNhap} bản nháp đang chờ bạn duyệt`, gap: true },
    t.gdChuaKhop > 0 && { href: "/app/tien-ve", chu: `${t.gdChuaKhop} khoản tiền về chưa biết của phòng nào`, gap: true },
    t.phongNo > 0 && { href: "/app/hoa-don", chu: `${t.phongNo} phòng còn nợ, tổng ${vnd(t.conNo)}`, gap: false },
    !state.nha_tro.ngan_hang && { href: "/app/cai-dat", chu: "Chưa cài tài khoản nhận tiền, hóa đơn chưa có mã QR", gap: true },
    state.phong.length === 0 && { href: "/app/tro-ly", chu: "Chưa có phòng nào. Nhắn trợ lý để thiết lập nhà trọ", gap: true },
  ].filter(Boolean) as { href: string; chu: string; gap: boolean }[];

  return (
    <>
      <TieuDe ten={`Kỳ thu ${ky}`} mo_ta={state.nha_tro.ten} />

      <div className="grid grid-cols-2 gap-x-4 gap-y-5 md:grid-cols-4">
        <Stat label="Còn phải thu" value={vnd(t.conNo)} hint={t.phongNo ? `${t.phongNo} phòng còn nợ` : "Không ai nợ"} tone={t.conNo ? "warn" : "good"} />
        <Stat label={t.kyMoi ? `Đã thu ${tenKy(t.kyMoi).toLowerCase()}` : "Đã thu"} value={vnd(t.daThu)} hint={t.phaiThu ? `trên ${vnd(t.phaiThu)}` : "chưa có hóa đơn"} tone="good" />
        <Stat label={`Hóa đơn ${ky}`} value={`${t.daLap}/${t.dangO}`} hint={t.daLap < t.dangO ? `phòng đã lập · ${t.daChot}/${t.dangO} đã chốt số` : "đã lập đủ"} tone={t.daLap < t.dangO ? "warn" : "good"} />
        <Stat label="Chờ duyệt" value={String(t.soNhap)} hint="bản nháp do trợ lý tạo" tone={t.soNhap ? "warn" : "default"} />
      </div>

      <section className="mt-8">
        <h2 className="font-bien text-2xl font-semibold">Dãy phòng</h2>
        <p className="mb-3 text-sm text-stone-600">Bấm vào một phòng để xem chỉ số và hóa đơn.</p>
        <DayPhong state={state} />
      </section>

      <section className="mt-8">
        <h2 className="mb-2 font-bien text-2xl font-semibold">Việc cần làm</h2>
        {viec.length === 0 ? (
          <p className="rounded-lg border border-stone-200 px-4 py-3 text-stone-600">Không còn việc gì. Tiền đã thu đủ, số đã chốt.</p>
        ) : (
          <ul className="divide-y divide-stone-200 border-y border-stone-200">
            {viec.map((v) => (
              <li key={v.href + v.chu}>
                <Link href={v.href} className="flex items-center gap-3 px-1 py-3 hover:bg-stone-50">
                  <span className={v.gap ? "h-2.5 w-2.5 shrink-0 rounded-full bg-dau" : "h-2.5 w-2.5 shrink-0 rounded-full bg-amber-500"} />
                  <span className="flex-1">{v.chu}</span>
                  <ChevronRight className="h-4 w-4 text-stone-400" />
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>
    </>
  );
}

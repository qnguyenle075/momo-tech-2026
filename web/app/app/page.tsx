"use client";

import { ChevronRight } from "lucide-react";
import Link from "next/link";
import { useEffect } from "react";
import DayPhong from "@/components/DayPhong";
import { Stat, TieuDe } from "@/components/ui";
import { kyThuong, vnd } from "@/lib/format";
import { tongHop, useNhaTro } from "@/lib/nha-tro";

export default function TongQuan() {
  const { state, taiLai } = useNhaTro();
  const t = tongHop(state);
  const ky = kyThuong(state.ky_hien_tai);

  // Mở Tổng quan là tải lại: hóa đơn / tiền về có thể vừa đổi ở trang khác hoặc máy khác
  useEffect(() => {
    void taiLai();
  }, [taiLai]);

  const viec = [
    t.chuaChot > 0 && { href: "/app/tro-ly", chu: `${t.chuaChot} phòng chưa chốt số ${ky}. Gửi ảnh công tơ cho trợ lý`, gap: true },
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

      {/* Con số in thẳng trên giấy, ngăn bằng đường kẻ; san hô chỉ khi đã thu xong */}
      <div className="grid grid-cols-2 gap-x-6 gap-y-6 border-y border-vach py-5 md:grid-cols-4">
        <Stat label="Còn phải thu" value={vnd(t.conNo)} hint={t.phongNo ? `${t.phongNo} phòng, cộng mọi kỳ` : "Không ai nợ"} />
        <Stat label={`Đã thu ${ky}`} value={vnd(t.daThu)} hint={t.phaiThu ? `Trên ${vnd(t.phaiThu)}` : "Chưa lập hóa đơn"} tone={t.phaiThu && t.daThu >= t.phaiThu ? "good" : "default"} />
        <Stat label="Đã lập hóa đơn" value={`${t.daLap}/${t.dangO}`} hint={`Đã chốt số ${t.daChot}/${t.dangO} phòng`} />
        <Stat label="Chờ duyệt" value={String(t.soNhap)} hint="Bản nháp trợ lý soạn" />
      </div>

      <div className="mt-10 grid grid-cols-1 gap-10 lg:grid-cols-[minmax(0,1fr)_17rem]">
        <section className="min-w-0">
          {/* Dấu ấn của màn hình: sổ phòng in trên một tờ giấy cotton */}
          <div className="giay-cotton-phang px-4 pb-2 pt-5 sm:px-6">
            <h2 className="mb-4 font-bien text-2xl">Sổ phòng {ky}</h2>
            <DayPhong state={state} />
          </div>
        </section>

        <section className="min-w-0">
          <h2 className="mb-4 mt-5 font-bien text-2xl">Việc cần làm</h2>
          {viec.length === 0 ? (
            <p className="border-t border-muc pt-3 text-muc-2">Không còn việc gì. Tiền đã thu đủ, số đã chốt.</p>
          ) : (
            <ul className="border-t border-muc">
              {viec.map((v) => (
                <li key={v.href + v.chu} className="border-b border-vach">
                  <Link href={v.href} className="flex items-start gap-3 px-1 py-3 transition-colors duration-[120ms] hover:bg-mat">
                    <span className="flex-1 text-[15px] leading-snug">{v.chu}</span>
                    <ChevronRight className="mt-0.5 h-4 w-4 shrink-0 text-muc-3" aria-hidden="true" />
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

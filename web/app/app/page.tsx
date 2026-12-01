"use client";

import { Camera, ChevronRight, Receipt } from "lucide-react";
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

  const tiLe = t.phaiThu ? Math.min(100, Math.round((t.daThu / t.phaiThu) * 100)) : 0;
  const the = "giay-cotton-phang px-5 py-5";

  return (
    <div className="flex flex-1 flex-col">
      <TieuDe ten={`Kỳ thu ${ky}`} mo_ta={state.nha_tro.ten}>
        <Link href="/app/hoa-don" className="nut-the nut-cotton inline-flex min-h-11 items-center gap-2 rounded-[8px] px-5 text-[15px] font-medium">
          <Receipt className="h-[18px] w-[18px]" aria-hidden="true" /> Hóa đơn
        </Link>
        <Link href="/app/tro-ly" className="nut-the nut-muc inline-flex min-h-11 items-center gap-2 rounded-[8px] px-5 text-[15px] font-medium">
          <Camera className="h-[18px] w-[18px]" aria-hidden="true" /> Gửi ảnh công tơ
        </Link>
      </TieuDe>

      {/* Bốn con số, mỗi số một thẻ giấy; san hô chỉ khi đã thu xong */}
      <div className="grid grid-cols-2 gap-3 sm:gap-4 xl:grid-cols-4">
        <div className={the}>
          <Stat label="Còn phải thu" value={vnd(t.conNo)} hint={t.phongNo ? `${t.phongNo} phòng, cộng mọi kỳ` : "Không ai nợ"} />
        </div>
        <div className={the}>
          <Stat label={`Đã thu ${ky}`} value={vnd(t.daThu)} hint={t.phaiThu ? `Trên ${vnd(t.phaiThu)}` : "Chưa lập hóa đơn"} tone={t.phaiThu && t.daThu >= t.phaiThu ? "good" : "default"} />
        </div>
        <div className={the}>
          <Stat label="Đã lập hóa đơn" value={`${t.daLap}/${t.dangO}`} hint={`Đã chốt số ${t.daChot}/${t.dangO} phòng`} />
        </div>
        <div className={the}>
          <Stat label="Chờ duyệt" value={String(t.soNhap)} hint="Bản nháp trợ lý soạn" />
        </div>
      </div>

      <div className="mt-6 grid flex-1 grid-cols-1 gap-6 2xl:grid-cols-[minmax(0,1fr)_23rem]">
        {/* Dấu ấn của màn hình: sổ phòng in trên một tờ giấy cotton, cao hết phần còn lại của màn hình */}
        <section className="giay-cotton-phang min-w-0 px-4 pb-3 pt-6 sm:px-7">
          <h2 className="mb-5 font-bien text-[1.75rem]">Sổ phòng {ky}</h2>
          <DayPhong state={state} />
        </section>

        <div className="grid min-w-0 gap-6 md:grid-cols-2 2xl:flex 2xl:flex-col">
          <section className="giay-cotton-phang px-6 py-6">
            <h2 className="font-bien text-[1.75rem]">Thu tiền {ky}</h2>
            {t.phaiThu ? (
              <>
                <p className="mt-4 font-bien text-[2.25rem] leading-none tabular-nums">
                  {vnd(t.daThu)}
                  <span className="ml-1.5 text-lg text-muc-3">/ {vnd(t.phaiThu)}</span>
                </p>
                <div className="ranh mt-4 h-3 overflow-hidden rounded-full p-0" role="img" aria-label={`Đã thu ${tiLe}%`}>
                  <div className="h-full origin-left rounded-full bg-muc" style={{ transform: `scaleX(${tiLe / 100})` }} />
                </div>
                <p className="mt-2 text-sm text-muc-2">Đã thu {tiLe}% số tiền của các hóa đơn đã lập</p>
              </>
            ) : (
              <p className="mt-3 text-muc-2">Chưa lập hóa đơn nào cho {ky}. Chốt số công tơ rồi nhắn trợ lý lập hóa đơn.</p>
            )}
          </section>

          <section className="giay-cotton-phang flex-1 px-6 py-6">
            <h2 className="mb-4 font-bien text-[1.75rem]">Việc cần làm</h2>
            {viec.length === 0 ? (
              <p className="border-t border-muc pt-3 text-muc-2">Không còn việc gì. Tiền đã thu đủ, số đã chốt.</p>
            ) : (
              <ul className="border-t border-muc">
                {viec.map((v) => (
                  <li key={v.href + v.chu} className="border-b border-vach last:border-b-0">
                    <Link href={v.href} className="flex items-start gap-3 px-1 py-3.5 transition-colors duration-[120ms] hover:bg-mat">
                      <span className="flex-1 text-base leading-snug">{v.chu}</span>
                      <ChevronRight className="mt-0.5 h-4 w-4 shrink-0 text-muc-3" aria-hidden="true" />
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}

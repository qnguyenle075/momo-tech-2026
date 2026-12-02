"use client";

// Thẻ hợp đồng trong khung chat (như thẻ mã QR của hóa đơn). Mã là mã BẢN NHÁP: hợp đồng sau khi duyệt mang đúng mã đó,
// nên thẻ luôn mở đúng: chờ duyệt → "Xem trước"; đã duyệt → "Xem và in"; đã bỏ, hoặc đã duyệt rồi xóa → ghi rõ.

import { FileSignature } from "lucide-react";
import Link from "next/link";
import { ngayVN, vnd } from "@/lib/format";
import { useNhaTro } from "@/lib/nha-tro";
import { cn } from "./ui";

import type { BanNhap } from "@/lib/types";

/** `tam`: bản nháp máy chủ vừa trả về, dùng khi dữ liệu nhà trọ chưa kịp tải lại (khỏi hiện nhầm "đã bị bỏ"). */
/** `daDuyet`: bản nháp trong tin nhắn đã được duyệt; không còn hợp đồng nghĩa là chủ trọ đã xóa, không phải đã bỏ. */
export default function TheHopDong({ id, tam, daDuyet }: { id: string; tam?: BanNhap; daDuyet?: boolean }) {
  const { state } = useNhaTro();
  const da = (state.hop_dong || []).find((x) => x.id === id);
  const nhap = state.ban_nhap.find((n) => n.id === id && n.loai === "hop_dong") ?? tam;
  const p = (da ?? nhap?.payload) as
    | { ma?: string; ten_nguoi_thue?: string; ngay_bat_dau?: string; ngay_ket_thuc?: string; tien_coc?: number }
    | undefined;

  return (
    <div className="giay-cotton-phang mt-2 flex max-w-md items-start gap-3 p-4">
      <FileSignature className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
      <div className="min-w-0 flex-1 text-[15px]">
        {p ? (
          <>
            <p className="font-semibold">
              Hợp đồng thuê {p.ma}
              {p.ten_nguoi_thue ? `, ${p.ten_nguoi_thue}` : ""}
            </p>
            <p className="text-muc-2">
              {ngayVN(p.ngay_bat_dau || "")} đến {ngayVN(p.ngay_ket_thuc || "")}, cọc {vnd(p.tien_coc || 0)}
            </p>
            <p className={cn("mt-0.5 text-sm", da ? "font-semibold" : "text-muc-2")}>{da ? "Đã duyệt" : "Bản nháp, chờ duyệt"}</p>
            <Link href={`/app/hop-dong?id=${id}`} className="mt-2 inline-block font-medium underline underline-offset-4">
              {da ? "Xem và in" : "Xem trước"}
            </Link>
          </>
        ) : (
          <p className="text-muc-2">{daDuyet ? "Hợp đồng này đã bị xóa khỏi app." : "Bản nháp hợp đồng này đã bị bỏ."}</p>
        )}
      </div>
    </div>
  );
}

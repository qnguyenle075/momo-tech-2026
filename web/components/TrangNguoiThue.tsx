"use client";

import { Check, CircleCheck, Copy, LoaderCircle, Receipt, TriangleAlert } from "lucide-react";
import { useSearchParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { tenKy, vnd } from "@/lib/format";
import type { DongTien } from "@/lib/types";
import { Card, Logo, cn } from "./ui";
import VietQR from "./VietQR";

type HoaDonCongKhai = {
  nha_tro: string;
  thu_nghiem: boolean;
  hoa_don: { ma_hd: string; ky: string; phong: string; ten_nguoi_thue: string; dong: DongTien[]; tong: number; da_thu: number; trang_thai: string };
  con_lai: number;
  thanh_toan: { ngan_hang: string; bin: string; so_tk: string; ten_tk: string; so_tien: number; noi_dung: string } | null;
};

function DongSaoChep({ nhan, giaTri, dam }: { nhan: string; giaTri: string; dam?: boolean }) {
  const [ok, setOk] = useState(false);
  return (
    <div className="flex items-center justify-between gap-3 py-2">
      <span className="text-sm text-muc-3">{nhan}</span>
      <button
        onClick={async () => {
          await navigator.clipboard.writeText(giaTri);
          setOk(true);
          setTimeout(() => setOk(false), 1500);
        }}
        className={cn("inline-flex items-center gap-1.5 rounded-lg px-2 py-1 text-right hover:bg-mat-2", dam ? "font-mono font-bold" : "font-medium")}
      >
        {giaTri}
        {ok ? <Check className="h-4 w-4 text-xanh" /> : <Copy className="h-4 w-4 text-muc-3" />}
      </button>
    </div>
  );
}

export default function TrangNguoiThue() {
  const t = useSearchParams().get("t") || "";
  const [d, setD] = useState<HoaDonCongKhai | null>(null);
  const [loi, setLoi] = useState("");

  const tai = useCallback(() => api<HoaDonCongKhai>(`/api/public/hoa-don?t=${encodeURIComponent(t)}`, { auth: false }), [t]);

  useEffect(() => {
    let huy = false;
    tai()
      .then((x) => !huy && setD(x))
      .catch((e) => !huy && setLoi((e as Error).message));
    return () => {
      huy = true;
    };
  }, [tai]);

  if (loi)
    return (
      <main className="grid flex-1 place-items-center p-6 text-center">
        <div>
          <TriangleAlert className="mx-auto h-8 w-8 text-dau" />
          <p className="mt-2 font-medium">{loi}</p>
          <p className="text-sm text-muc-3">Kiểm tra lại đường link chủ trọ gửi.</p>
        </div>
      </main>
    );
  if (!d)
    return (
      <main className="grid flex-1 place-items-center p-10 text-muc-3">
        <LoaderCircle className="h-6 w-6 animate-spin" />
      </main>
    );

  const h = d.hoa_don;
  const tt = d.thanh_toan;
  const daDu = d.con_lai <= 0;

  return (
    <main className="mx-auto w-full max-w-md flex-1 px-4 pb-10 pt-5">
      <div className="mb-4 flex items-center justify-between">
        <Logo className="text-sm" />
        <span className="text-xs text-muc-3">Mã {h.ma_hd}</span>
      </div>

      <Card className="overflow-hidden">
        <div className={cn("px-5 pb-5 pt-4 text-tren-bien", daDu ? "bg-xanh" : "bg-bien-700")}>
          <p className="text-sm text-tren-bien/80">{d.nha_tro}</p>
          <p className="text-lg font-semibold">
            Phòng {h.phong}, {tenKy(h.ky).toLowerCase()}
          </p>
          <p className="mt-3 text-sm text-tren-bien/80">{daDu ? "Đã thanh toán đủ" : "Số tiền cần thanh toán"}</p>
          <p className="text-3xl font-bold tabular-nums tracking-tight">{daDu ? vnd(h.tong) : vnd(d.con_lai)}</p>
          {daDu && (
            <p className="mt-2 inline-flex items-center gap-1.5 rounded-full bg-giay/15 px-2.5 py-1 text-sm">
              <CircleCheck className="h-4 w-4" /> Cảm ơn bạn!
            </p>
          )}
        </div>

        {d.thu_nghiem && (
          <p className="flex items-start gap-2 bg-vang-nen px-5 py-2.5 text-xs text-vang">
            <TriangleAlert className="mt-0.5 h-3.5 w-3.5 shrink-0" /> Hóa đơn thử nghiệm, dữ liệu giả. Không chuyển tiền thật.
          </p>
        )}

        <div className="px-5 py-4">
          <p className="mb-2 flex items-center gap-1.5 text-sm font-semibold text-muc-3">
            <Receipt className="h-4 w-4" /> Chi tiết
          </p>
          <table className="w-full text-[15px]">
            <tbody>
              {h.dong.map((x) => (
                <tr key={x.ma}>
                  <td className="py-1 text-muc-2">{x.mo_ta}</td>
                  <td className="py-1 text-right tabular-nums">{vnd(x.thanh_tien)}</td>
                </tr>
              ))}
              <tr className="border-t border-vach font-semibold">
                <td className="pt-2">Tổng</td>
                <td className="pt-2 text-right tabular-nums">{vnd(h.tong)}</td>
              </tr>
              {h.da_thu > 0 && (
                <tr className="text-xanh">
                  <td>Đã thanh toán</td>
                  <td className="text-right tabular-nums">−{vnd(h.da_thu)}</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {!daDu && (
          <div className="border-t border-vach bg-mat/70 px-5 py-5">
            {tt ? (
              <>
                <p className="mb-3 text-center text-sm text-muc-2">Quét mã bằng app ngân hàng hoặc ví điện tử</p>
                <VietQR bin={tt.bin} soTk={tt.so_tk} soTien={tt.so_tien} noiDung={tt.noi_dung} />
                <div className="mt-4 divide-y divide-vach rounded-xl bg-giay px-3 ring-1 ring-muc/5">
                  <DongSaoChep nhan="Ngân hàng" giaTri={tt.ngan_hang} />
                  <DongSaoChep nhan="Số tài khoản" giaTri={tt.so_tk} />
                  <DongSaoChep nhan="Chủ tài khoản" giaTri={tt.ten_tk} />
                  <DongSaoChep nhan="Nội dung" giaTri={tt.noi_dung} dam />
                </div>
                <p className="mt-2 text-center text-xs text-muc-3">Giữ nguyên nội dung để hệ thống tự xác nhận khi tiền về.</p>
              </>
            ) : (
              <p className="text-center text-sm text-muc-2">Chủ trọ chưa cài tài khoản nhận tiền. Vui lòng liên hệ chủ trọ.</p>
            )}
          </div>
        )}

      </Card>
    </main>
  );
}

"use client";

import { Check, CircleCheck, Copy, ImageUp, LoaderCircle, Receipt, TriangleAlert } from "lucide-react";
import { useSearchParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { api, taiAnh } from "@/lib/api";
import { thuNhoAnh } from "@/lib/image";
import { tenHd, vnd } from "@/lib/format";
import type { DongTien } from "@/lib/types";
import { Button, ConDau, Logo, cn } from "./ui";
import VietQR from "./VietQR";

type HoaDonCongKhai = {
  nha_tro: string;
  thu_nghiem: boolean;
  hoa_don: { ma_hd: string; ky: string; phong: string; ten_nguoi_thue: string; dong: DongTien[]; tong: number; da_thu: number; trang_thai: string; bien_lai_cho?: boolean };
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
        {ok ? <Check className="h-4 w-4 text-muc" /> : <Copy className="h-4 w-4 text-muc-3" />}
      </button>
    </div>
  );
}

/**
 * Người thuê chuyển khoản xong thì gửi ảnh biên lai. AI đọc, code đối chiếu với hóa đơn, chủ trọ xem app ngân hàng
 * rồi bấm duyệt mới tính là đã thu (biên lai có thể làm giả, nên không bao giờ tự đánh dấu đã thu).
 */
function GuiBienLai({ t, daGui, onXong }: { t: string; daGui: boolean; onXong: () => Promise<void> }) {
  const chon = useRef<HTMLInputElement>(null);
  const [dang, setDang] = useState(false);
  const [loi, setLoi] = useState("");

  async function gui(file: File) {
    setDang(true);
    setLoi("");
    try {
      const key = await taiAnh(await thuNhoAnh(file), "/api/public/bien-lai/upload-url", { t });
      await api("/api/public/bien-lai", { body: { t, key }, auth: false });
      await onXong();
    } catch (e) {
      setLoi((e as Error).message);
    } finally {
      setDang(false);
    }
  }

  return (
    <div className="mt-5 border-t border-vach pt-5">
      <input
        ref={chon}
        type="file"
        accept="image/*"
        hidden
        onChange={(e) => {
          const f = e.target.files?.[0];
          e.target.value = "";
          if (f) void gui(f);
        }}
      />
      {daGui ? (
        <div className="text-center">
          <p className="inline-flex items-center gap-1.5 font-semibold">
            <CircleCheck className="h-4 w-4" aria-hidden="true" /> Đã gửi biên lai
          </p>
          <p className="mt-1 text-sm text-muc-2">Chủ trọ sẽ kiểm tra tài khoản và xác nhận. Bạn không cần làm gì thêm.</p>
          <button
            type="button"
            onClick={() => chon.current?.click()}
            disabled={dang}
            className="mt-2 text-sm font-medium text-muc underline underline-offset-4 disabled:opacity-55"
          >
            {dang ? "Đang gửi…" : "Gửi lại biên lai khác"}
          </button>
        </div>
      ) : (
        <>
          <Button size="lg" className="w-full" onClick={() => chon.current?.click()} disabled={dang}>
            {dang ? <LoaderCircle className="h-5 w-5 animate-spin" /> : <ImageUp className="h-5 w-5" aria-hidden="true" />}
            {dang ? "Đang gửi biên lai…" : "Tôi đã chuyển khoản, gửi biên lai"}
          </Button>
          <p className="mt-2 text-center text-xs text-muc-3">Chụp màn hình kết quả chuyển khoản trong app ngân hàng rồi chọn ảnh đó.</p>
        </>
      )}
      {loi && (
        <p className="mt-2 text-center text-sm text-dau" role="alert">
          {loi}
        </p>
      )}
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
    // Coral: tờ hóa đơn bằng giấy cotton đặt trên mặt bàn; đã thanh toán thì con dấu "Đã thu" ép mực san hô
    <main className="ban flex-1">
      <div className="mx-auto w-full max-w-md px-4 pb-10 pt-5">
      <div className="mb-4 flex items-center justify-between">
        <Logo className="text-base" />
        <span className="text-xs text-muc-3">Mã {h.ma_hd}</span>
      </div>

      <div className="giay-cotton overflow-hidden">
        <div className="relative px-5 pb-5 pt-5">
          <p className="text-sm text-muc-3">{d.nha_tro}</p>
          <p className="font-bien text-xl">
            Phòng {h.phong}, {tenHd(h).toLowerCase()}
          </p>
          <p className="mt-4 text-sm text-muc-3">{daDu ? "Đã thanh toán đủ" : "Số tiền cần thanh toán"}</p>
          <div className="flex flex-wrap items-end justify-between gap-x-4 gap-y-2">
            <p className="font-bien text-[2.4rem] leading-none tabular-nums">{daDu ? vnd(h.tong) : vnd(d.con_lai)}</p>
            {daDu && <ConDau trangThai="da_thu" lon className="mb-0.5" />}
          </div>
          {daDu && (
            <p className="mt-3 inline-flex items-center gap-1.5 text-sm text-muc-2">
              <CircleCheck className="h-4 w-4" aria-hidden="true" /> Cảm ơn bạn!
            </p>
          )}
        </div>

        {d.thu_nghiem && (
          <p className="flex items-start gap-2 border-y border-vach px-5 py-2.5 text-xs text-muc-2">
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
                <tr className="text-muc-2">
                  <td>Đã thanh toán</td>
                  <td className="text-right tabular-nums">−{vnd(h.da_thu)}</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {!daDu && (
          <div className="border-t border-vach px-5 py-5">
            {tt ? (
              <>
                <p className="mb-3 text-center text-sm text-muc-2">Quét mã bằng app ngân hàng hoặc ví điện tử</p>
                <VietQR bin={tt.bin} soTk={tt.so_tk} soTien={tt.so_tien} noiDung={tt.noi_dung} />
                <div className="mt-4 divide-y divide-vach border-y border-vach">
                  <DongSaoChep nhan="Ngân hàng" giaTri={tt.ngan_hang} />
                  <DongSaoChep nhan="Số tài khoản" giaTri={tt.so_tk} />
                  <DongSaoChep nhan="Chủ tài khoản" giaTri={tt.ten_tk} />
                  <DongSaoChep nhan="Nội dung" giaTri={tt.noi_dung} dam />
                </div>
                <p className="mt-2 text-center text-xs text-muc-3">Giữ nguyên nội dung chuyển khoản để chủ trọ đối chiếu nhanh.</p>
                <GuiBienLai t={t} daGui={!!h.bien_lai_cho} onXong={async () => setD(await tai())} />
              </>
            ) : (
              <p className="text-center text-sm text-muc-2">Chủ trọ chưa cài tài khoản nhận tiền. Vui lòng liên hệ chủ trọ.</p>
            )}
          </div>
        )}

      </div>
      </div>
    </main>
  );
}

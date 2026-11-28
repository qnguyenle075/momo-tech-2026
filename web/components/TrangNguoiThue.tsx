"use client";

import { useSearchParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { api, taiAnh, tenKy, vnd, type DongTien } from "@/lib/api";
import { thuNhoAnh } from "@/lib/image";

type HoaDonCongKhai = {
  nha_tro: string;
  demo: boolean;
  hoa_don: { ma_hd: string; ky: string; phong: string; ten_nguoi_thue: string; dong: DongTien[]; tong: number; da_thu: number; trang_thai: string };
  con_lai: number;
  thanh_toan: { ngan_hang: string; bin: string; so_tk: string; ten_tk: string; so_tien: number; noi_dung: string } | null;
};

export default function TrangNguoiThue() {
  const t = useSearchParams().get("t") || "";
  const [d, setD] = useState<HoaDonCongKhai | null>(null);
  const [loi, setLoi] = useState("");
  const [guiBL, setGuiBL] = useState<"" | "dang" | string>("");
  const chon = useRef<HTMLInputElement>(null);

  const tai = useCallback(
    () => api<HoaDonCongKhai>(`/api/public/hoa-don?t=${encodeURIComponent(t)}`, { auth: false }),
    [t],
  );

  useEffect(() => {
    let huy = false;
    tai()
      .then((x) => !huy && setD(x))
      .catch((e) => !huy && setLoi((e as Error).message));
    return () => {
      huy = true;
    };
  }, [tai]);

  if (loi) return <p className="p-10 text-center text-red-600">{loi}</p>;
  if (!d) return <p className="p-10 text-center text-stone-500">Đang tải hóa đơn…</p>;

  const h = d.hoa_don;
  const tt = d.thanh_toan;
  const qr =
    tt && d.con_lai > 0
      ? `https://img.vietqr.io/image/${tt.bin}-${tt.so_tk}-compact2.png?amount=${tt.so_tien}&addInfo=${encodeURIComponent(tt.noi_dung)}&accountName=${encodeURIComponent(tt.ten_tk)}`
      : null;

  return (
    <main className="mx-auto w-full max-w-md flex-1 p-4">
      <div className="rounded-2xl border border-stone-200 bg-white p-5">
        <p className="text-sm text-stone-500">{d.nha_tro}</p>
        <h1 className="text-xl font-bold">
          Hóa đơn {h.phong} · {tenKy(h.ky)}
        </h1>
        {d.demo && <p className="mt-1 text-xs text-amber-700">Đây là hóa đơn DEMO với dữ liệu giả. Không chuyển tiền thật.</p>}

        <table className="mt-4 w-full text-[15px]">
          <tbody>
            {h.dong.map((x) => (
              <tr key={x.ma}>
                <td className="py-1 text-stone-600">{x.mo_ta}</td>
                <td className="py-1 text-right">{vnd(x.thanh_tien)}</td>
              </tr>
            ))}
            <tr className="border-t border-stone-200 text-lg font-bold">
              <td className="pt-2">Tổng</td>
              <td className="pt-2 text-right">{vnd(h.tong)}</td>
            </tr>
            {h.da_thu > 0 && (
              <tr>
                <td className="text-stone-600">Đã thanh toán</td>
                <td className="text-right text-emerald-700">−{vnd(h.da_thu)}</td>
              </tr>
            )}
          </tbody>
        </table>

        {d.con_lai <= 0 ? (
          <p className="mt-4 rounded-xl bg-emerald-50 p-3 text-center font-semibold text-emerald-800">✓ Đã thanh toán đủ. Cảm ơn bạn!</p>
        ) : (
          <div className="mt-4 rounded-xl bg-teal-50 p-4 text-center">
            <p className="text-sm text-teal-900">Còn phải trả</p>
            <p className="text-2xl font-bold text-teal-800">{vnd(d.con_lai)}</p>
            {qr ? (
              <>
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={qr} alt="Mã VietQR" className="mx-auto mt-3 w-64 rounded-lg bg-white" />
                <p className="mt-2 text-sm">
                  {tt!.ngan_hang} · <b>{tt!.so_tk}</b> · {tt!.ten_tk}
                </p>
                <p className="text-sm">
                  Nội dung chuyển khoản: <b className="font-mono">{tt!.noi_dung}</b>
                </p>
                <p className="mt-1 text-xs text-stone-500">Giữ nguyên nội dung để hệ thống tự xác nhận.</p>
              </>
            ) : (
              <p className="mt-2 text-sm text-stone-600">Chủ trọ chưa cài tài khoản nhận tiền. Vui lòng liên hệ chủ trọ.</p>
            )}
          </div>
        )}

        {d.con_lai > 0 && (
          <div className="mt-4 border-t border-stone-200 pt-4">
            <p className="text-sm text-stone-600">Đã chuyển khoản? Gửi ảnh biên lai để chủ trọ xác nhận nhanh hơn.</p>
            <input
              ref={chon}
              type="file"
              accept="image/*"
              hidden
              onChange={async (e) => {
                const f = e.target.files?.[0];
                e.target.value = "";
                if (!f) return;
                setGuiBL("dang");
                try {
                  const key = await taiAnh(await thuNhoAnh(f), "/api/public/upload-url", { t });
                  const r = await api<{ thong_bao: string }>("/api/public/bien-lai", { body: { t, key }, auth: false });
                  setGuiBL(r.thong_bao);
                  tai().then(setD).catch(() => {});
                } catch (err) {
                  setGuiBL(`⚠️ ${(err as Error).message}`);
                }
              }}
            />
            <button
              onClick={() => chon.current?.click()}
              disabled={guiBL === "dang"}
              className="mt-2 w-full rounded-xl border border-teal-700 py-2.5 font-medium text-teal-800 disabled:opacity-50"
            >
              {guiBL === "dang" ? "Đang gửi…" : "Gửi ảnh biên lai"}
            </button>
            {guiBL && guiBL !== "dang" && <p className="mt-2 text-sm">{guiBL}</p>}
          </div>
        )}
      </div>
      <p className="mt-4 text-center text-xs text-stone-400">Mã hóa đơn {h.ma_hd}</p>
    </main>
  );
}

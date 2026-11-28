"use client";

import QRCode from "qrcode";
import { useEffect, useState } from "react";
import { chuoiVietQR } from "@/lib/vietqr";

export default function VietQR({ bin, soTk, soTien, noiDung }: { bin: string; soTk: string; soTien: number; noiDung: string }) {
  const [src, setSrc] = useState("");
  useEffect(() => {
    let huy = false;
    QRCode.toDataURL(chuoiVietQR({ bin, soTk, soTien, noiDung }), { margin: 1, width: 560, errorCorrectionLevel: "M" })
      .then((u) => !huy && setSrc(u))
      .catch(() => {});
    return () => {
      huy = true;
    };
  }, [bin, soTk, soTien, noiDung]);

  return (
    <div className="mx-auto w-56 rounded-2xl bg-white p-3 shadow-sm ring-1 ring-stone-900/10">
      {src ? (
        // eslint-disable-next-line @next/next/no-img-element
        <img src={src} alt="Mã VietQR" className="aspect-square w-full" />
      ) : (
        <div className="aspect-square w-full animate-pulse rounded-lg bg-stone-100" />
      )}
      <p className="mt-2 text-center text-[11px] font-semibold tracking-wider text-stone-500">VIETQR · NAPAS 247</p>
    </div>
  );
}

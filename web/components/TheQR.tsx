"use client";

// Thẻ mã VietQR của MỘT hóa đơn: hiện ngay trong chat và sau khi duyệt lập hóa đơn.
// Chuỗi QR do code tạo (lib/vietqr.ts, chuẩn EMVCo/NAPAS), nội dung chuyển khoản = MÃ HÓA ĐƠN để tiền về tự khớp.
// Mô hình AI không bao giờ tự viết link/QR thanh toán.

import { Check, Download, Send } from "lucide-react";
import Link from "next/link";
import QRCode from "qrcode";
import { useEffect, useState } from "react";
import { tenKy, vnd } from "@/lib/format";
import { guiChoNguoiThue } from "@/lib/gui-link";
import { useNhaTro } from "@/lib/nha-tro";
import { chuoiVietQR } from "@/lib/vietqr";
import { PhongTag } from "./ui";

export default function TheQR({ maHd }: { maHd: string }) {
  const { state } = useNhaTro();
  const h = state.hoa_don.find((x) => x.ma_hd === maHd);
  const nh = state.nha_tro.ngan_hang;
  const conLai = h ? h.tong - h.da_thu : 0;
  const chuoi = h && nh && conLai > 0 ? chuoiVietQR({ bin: nh.bin, soTk: nh.so_tk, soTien: conLai, noiDung: h.ma_hd }) : "";
  const [anh, setAnh] = useState<{ chuoi: string; src: string } | null>(null);
  const [daChep, setDaChep] = useState(false);

  useEffect(() => {
    if (!chuoi) return;
    let huy = false;
    QRCode.toDataURL(chuoi, { margin: 2, width: 560, errorCorrectionLevel: "M" })
      .then((src) => !huy && setAnh({ chuoi, src }))
      .catch(() => {});
    return () => {
      huy = true;
    };
  }, [chuoi]);

  if (!h) return null;
  const src = anh?.chuoi === chuoi ? anh.src : "";

  return (
    // Không đóng khung: thẻ này nằm trong khung chat / khung duyệt, khung trong khung là mẫu máy làm (Hallmark gate 4)
    <div className="mt-3 flex gap-3 border-t border-vach pt-3">
      <div className="w-32 shrink-0">
        {conLai <= 0 ? (
          <div className="grid aspect-square place-items-center rounded-md bg-xanh-nen text-center text-sm font-medium text-xanh">Đã thu đủ</div>
        ) : !nh ? (
          <div className="grid aspect-square place-items-center rounded-md bg-mat p-2 text-center text-xs text-muc-2">
            Chưa cài tài khoản nhận tiền.{" "}
            <Link href="/app/cai-dat" className="font-medium text-bien-700 underline">
              Cài đặt
            </Link>
          </div>
        ) : src ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img src={src} alt={`Mã VietQR hóa đơn ${h.ma_hd}`} className="aspect-square w-full" />
        ) : (
          <div className="aspect-square w-full animate-pulse rounded-md bg-mat-2" />
        )}
      </div>
      <div className="min-w-0 flex-1 text-sm">
        <div className="flex items-center gap-2">
          <PhongTag ma={h.phong} />
          <span className="font-medium">{tenKy(h.ky)}</span>
        </div>
        <p className="mt-1.5 font-bien text-2xl font-semibold leading-none tabular-nums">{vnd(Math.max(conLai, 0))}</p>
        {nh && (
          <p className="mt-1 truncate text-xs text-muc-3">
            {nh.ten_ngan_hang}, {nh.so_tk}
          </p>
        )}
        <p className="text-xs text-muc-3">
          Nội dung CK: <b className="font-mono text-muc">{h.ma_hd}</b>
        </p>
        <div className="mt-2 flex flex-wrap gap-1.5">
          {src && (
            <a
              href={src}
              download={`QR-${h.phong}-${h.ky}.png`}
              className="inline-flex items-center gap-1 rounded-md bg-bien-700 px-2 py-1 text-xs font-medium text-tren-bien hover:bg-bien-800"
            >
              <Download className="h-3.5 w-3.5" /> Tải ảnh QR
            </a>
          )}
          {conLai > 0 && (
            <button
              onClick={async () => setDaChep((await guiChoNguoiThue(h)) === "da_chep")}
              title="Link trang hóa đơn có mã QR để người thuê tự quét"
              className="inline-flex items-center gap-1 rounded-md bg-mat-2 px-2 py-1 text-xs font-medium text-muc-2 hover:bg-vach"
            >
              {daChep ? <Check className="h-3.5 w-3.5" /> : <Send className="h-3.5 w-3.5" />} {daChep ? "Đã chép link và lời nhắn" : "Gửi cho người thuê"}
            </button>
          )}
          <a
            href={`/hoa-don?t=${h.token}`}
            target="_blank"
            className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-xs font-medium text-bien-700 underline"
          >
            Trang người thuê
          </a>
        </div>
      </div>
    </div>
  );
}

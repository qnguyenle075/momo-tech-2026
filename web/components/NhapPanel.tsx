"use client";

import {
  Banknote,
  Building2,
  FileSignature,
  Check,
  ClipboardCheck,
  Gauge,
  Image as ImageIcon,
  LoaderCircle,
  Receipt,
  TriangleAlert,
  Users,
  X,
} from "lucide-react";
import { useState } from "react";
import { api } from "@/lib/api";
import { vnd } from "@/lib/format";
import type { BanNhap } from "@/lib/types";
import AnhS3 from "./AnhS3";
import TheQR from "./TheQR";
import { Button, Card, cn } from "./ui";

const LOAI: Record<string, { ten: string; icon: typeof Gauge }> = {
  tao_nha_tro: { ten: "Thiết lập nhà trọ", icon: Building2 },
  ghi_chi_so: { ten: "Chỉ số đồng hồ", icon: Gauge },
  cap_nhat_phong: { ten: "Cập nhật phòng", icon: Users },
  dieu_chinh: { ten: "Cộng / trừ tiền", icon: Banknote },
  thu_tien: { ten: "Đã thu tiền", icon: Banknote },
  hoa_don_rieng: { ten: "Hóa đơn riêng", icon: Receipt },
  huy_thu: { ten: "Hủy ghi thu", icon: Banknote },
  bien_lai: { ten: "Biên lai người thuê gửi", icon: Receipt },
  hop_dong: { ten: "Hợp đồng thuê phòng", icon: FileSignature },
  lap_hoa_don: { ten: "Lập hóa đơn", icon: Receipt },
  ngan_hang: { ten: "Tài khoản nhận tiền", icon: Banknote },
  bang_gia: { ten: "Bảng giá", icon: Building2 },
};

type DocBienLai = { so_tien?: number | null; thoi_gian?: string | null; noi_dung?: string | null; ten_nguoi_nhan?: string | null; so_tai_khoan_nhan?: string | null; ngan_hang?: string | null };

/** Biên lai người thuê gửi: ảnh, những gì AI đọc được, và lời nhắc xem app ngân hàng trước khi duyệt. */
function BienLai({ anhKey, doc, xemAnh }: { anhKey: string; doc?: DocBienLai; xemAnh: (url: string) => void }) {
  const dong: [string, string | null | undefined][] = [
    ["Số tiền", doc?.so_tien != null ? vnd(doc.so_tien) : null],
    ["Nội dung", doc?.noi_dung],
    ["Người nhận", [doc?.ten_nguoi_nhan, doc?.so_tai_khoan_nhan].filter(Boolean).join(", ") || null],
    ["Ngân hàng", doc?.ngan_hang],
    ["Thời gian", doc?.thoi_gian],
  ];
  return (
    <div className="mt-2 flex gap-3">
      <AnhS3 s3Key={anhKey} alt="Biên lai người thuê gửi" className="h-32 w-24 shrink-0 ring-1 ring-muc/10" onClick={xemAnh} />
      <div className="min-w-0 text-sm">
        <dl className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-3 gap-y-0.5">
          {dong.map(([k, v]) => (
            <div key={k} className="contents">
              <dt className="text-muc-3">{k}</dt>
              <dd className="break-words">{v || <span className="text-muc-3">không đọc được</span>}</dd>
            </div>
          ))}
        </dl>
        <p className="mt-1.5 font-medium">Mở app ngân hàng xem đã nhận tiền chưa rồi mới bấm Duyệt.</p>
      </div>
    </div>
  );
}

export default function NhapPanel({
  nhaps,
  onXong,
  gon = false,
  onDaXuLy,
}: {
  nhaps: BanNhap[];
  onXong: () => Promise<void>;
  /** Trong khung chat: khung gọn hơn; mã QR hóa đơn vừa lập do tin nhắn hiện (onDaXuLy), không hiện ở đây. */
  gon?: boolean;
  /** Báo cho khung chat: bản nháp vừa duyệt / bỏ, kèm các hóa đơn vừa lập (để hiện thẻ QR ngay dưới tin). */
  onDaXuLy?: (id: string, viec: "duyet" | "huy", hoaDon: string[]) => void;
}) {
  const [dangXuLy, setDangXuLy] = useState<string | null>(null);
  const [loi, setLoi] = useState("");
  const [anhMo, setAnhMo] = useState<string | null>(null);
  const [vuaLap, setVuaLap] = useState<string[]>([]); // hóa đơn vừa lập → hiện mã VietQR ngay

  async function lam(id: string, viec: "duyet" | "huy", taiLai = true) {
    setDangXuLy(id);
    setLoi("");
    try {
      const r = await api<{ hoa_don?: string[] }>(`/api/nhap/${id}/${viec}`, {
        body: {},
      });
      onDaXuLy?.(id, viec, r.hoa_don || []);
      if (r.hoa_don?.length && !gon)
        setVuaLap((v) => [
          ...r.hoa_don!,
          ...v.filter((m) => !r.hoa_don!.includes(m)),
        ]);
      if (taiLai) await onXong();
    } catch (e) {
      setLoi((e as Error).message);
    } finally {
      setDangXuLy(null);
    }
  }

  async function duyetHet() {
    for (const n of nhaps) {
      if (n.canh_bao.some((c) => c.muc === "loi")) continue; // mục có lỗi để chủ trọ tự xem
      await lam(n.id, "duyet", false);
    }
    await onXong();
  }

  async function xemAnh(key: string) {
    const { url } = await api<{ url: string }>(
      `/api/anh?key=${encodeURIComponent(key)}`,
    );
    setAnhMo(url);
  }

  const theQR =
    vuaLap.length > 0 ? (
      <div className="giay-cotton-phang mb-4 p-4">
        <p className="font-semibold text-in">
          Đã lập {vuaLap.length} hóa đơn. Mã QR để gửi người thuê:
        </p>
        <div className="grid gap-x-3 sm:grid-cols-2">
          {vuaLap.map((m) => (
            <TheQR key={m} maHd={m} />
          ))}
        </div>
      </div>
    ) : null;

  if (nhaps.length === 0) return theQR;

  return (
    <>
      {theQR}
      <Card className={cn("overflow-hidden ring-vang-vien/70", gon && "mt-2 shadow-none")}>
        <div className={cn("flex items-center gap-2 border-b border-vang-vien bg-vang-nen px-4", gon ? "py-2" : "py-2.5")}>
          <ClipboardCheck className="h-4.5 w-4.5 text-vang" />
          <p className={cn("flex-1 font-semibold text-vang", gon && "text-sm")}>
            {gon ? `Duyệt ngay tại đây (${nhaps.length})` : `Chờ bạn duyệt (${nhaps.length})`}
          </p>
          {nhaps.length > 1 && (
            <Button
              size="sm"
              variant="secondary"
              onClick={duyetHet}
              disabled={!!dangXuLy}
            >
              <Check className="h-4 w-4" /> Duyệt tất cả
            </Button>
          )}
        </div>
        <ul className="divide-y divide-vach">
          {nhaps.map((n) => {
            const loai = LOAI[n.loai] || { ten: n.loai, icon: ClipboardCheck };
            const anhKey = (n.payload as { anh_key?: string }).anh_key;
            const anhCatKey = (n.payload as { anh_cat_key?: string })
              .anh_cat_key;
            const xemTruoc = (
              n.payload as { xem_truoc?: { ma: string; tong: number }[] }
            ).xem_truoc;
            const coLoi = n.canh_bao.some((c) => c.muc === "loi");
            return (
              <li key={n.id} className="flex gap-3 px-4 py-3">
                <span title={loai.ten} aria-label={loai.ten} className={cn("mt-0.5 shrink-0", coLoi ? "text-dau" : "text-muc-3")}>
                  <loai.icon className="h-5 w-5" aria-hidden="true" />
                </span>
                <div className="min-w-0 flex-1">
                  <p className="font-medium leading-snug">{n.mo_ta}</p>
                  {anhCatKey && (
                    <div className="mt-2">
                      <AnhS3
                        s3Key={anhCatKey}
                        alt="Dải số đã phóng to"
                        className="h-16 w-full max-w-sm ring-1 ring-muc/10"
                        onClick={setAnhMo}
                      />
                      <p className="mt-0.5 text-xs text-muc-3">
                        Dải số AI đã cắt và phóng to. Đối chiếu nhanh trước khi
                        duyệt
                      </p>
                    </div>
                  )}
                  {xemTruoc && (
                    <div className="mt-2 grid grid-cols-2 gap-x-4 gap-y-1 rounded-xl bg-mat p-2.5 text-sm sm:grid-cols-3">
                      {xemTruoc.map((x) => (
                        <span key={x.ma} className="flex justify-between gap-2">
                          <span className="text-muc-3">{x.ma}</span>
                          <b className="tabular-nums">{vnd(x.tong)}</b>
                        </span>
                      ))}
                    </div>
                  )}
                  {n.loai === "bien_lai" && anhKey && (
                    <BienLai anhKey={anhKey} doc={(n.payload as { doc?: DocBienLai }).doc} xemAnh={setAnhMo} />
                  )}
                  {n.canh_bao.map((c) => (
                    <p
                      key={c.ma + c.thong_diep}
                      className={cn(
                        "mt-2 flex items-start gap-1.5 rounded-lg px-2 py-1.5 text-sm",
                        c.muc === "loi"
                          ? "bg-dau-nen text-dau"
                          : "bg-vang-nen text-vang",
                      )}
                    >
                      <TriangleAlert className="mt-0.5 h-4 w-4 shrink-0" />
                      {c.thong_diep}
                    </p>
                  ))}
                  <div className="mt-2.5 flex flex-wrap gap-2">
                    <Button
                      size="sm"
                      onClick={() => lam(n.id, "duyet")}
                      disabled={!!dangXuLy}
                    >
                      {dangXuLy === n.id ? (
                        <LoaderCircle className="h-4 w-4 animate-spin" />
                      ) : (
                        <Check className="h-4 w-4" />
                      )}
                      Duyệt
                    </Button>
                    <Button
                      size="sm"
                      variant="secondary"
                      onClick={() => lam(n.id, "huy")}
                      disabled={!!dangXuLy}
                    >
                      <X className="h-4 w-4" /> Bỏ
                    </Button>
                    {anhKey && (
                      <Button
                        size="sm"
                        variant="ghost"
                        onClick={() => xemAnh(anhKey)}
                      >
                        <ImageIcon className="h-4 w-4" /> Ảnh gốc
                      </Button>
                    )}
                  </div>
                </div>
              </li>
            );
          })}
        </ul>
        {loi && (
          <p className="border-t border-vach px-4 py-2 text-sm text-dau">
            {loi}
          </p>
        )}
        {anhMo && (
          <div
            className="fixed inset-0 z-50 grid place-items-center bg-muc/75 p-4"
            onClick={() => setAnhMo(null)}
          >
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={anhMo}
              alt="Ảnh đồng hồ"
              className="max-h-[90vh] max-w-full rounded-2xl"
            />
          </div>
        )}
      </Card>
    </>
  );
}

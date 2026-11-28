"use client";

import { useState } from "react";
import { api, vnd, type BanNhap } from "@/lib/api";

const NHAN: Record<string, string> = {
  tao_nha_tro: "Thiết lập nhà trọ",
  ghi_chi_so: "Chỉ số đồng hồ",
  cap_nhat_phong: "Cập nhật phòng",
  dieu_chinh: "Cộng / trừ tiền",
  lap_hoa_don: "Lập hóa đơn",
  khop_giao_dich: "Khớp tiền về (AI đề xuất)",
};

export default function NhapPanel({ nhaps, onXong }: { nhaps: BanNhap[]; onXong: () => Promise<void> }) {
  const [dangXuLy, setDangXuLy] = useState<string | null>(null);
  const [loi, setLoi] = useState("");
  const [anhMo, setAnhMo] = useState<string | null>(null);

  async function lam(id: string, viec: "duyet" | "huy") {
    setDangXuLy(id);
    setLoi("");
    try {
      await api(`/api/nhap/${id}/${viec}`, { body: {} });
      await onXong();
    } catch (e) {
      setLoi((e as Error).message);
    } finally {
      setDangXuLy(null);
    }
  }

  async function duyetHet() {
    for (const n of nhaps) {
      if (n.canh_bao.some((c) => c.muc === "loi")) continue; // để chủ trọ tự xem các nháp có lỗi
      await lam(n.id, "duyet");
    }
  }

  async function xemAnh(key: string) {
    const { url } = await api<{ url: string }>(`/api/anh?key=${encodeURIComponent(key)}`);
    setAnhMo(url);
  }

  if (nhaps.length === 0) return null;

  return (
    <section className="rounded-2xl border-2 border-amber-300 bg-amber-50 p-3">
      <div className="mb-2 flex items-center justify-between">
        <p className="font-semibold text-amber-900">Chờ bạn duyệt ({nhaps.length})</p>
        {nhaps.length > 1 && (
          <button onClick={duyetHet} disabled={!!dangXuLy} className="text-sm font-medium text-teal-800 underline">
            Duyệt tất cả (trừ mục có lỗi)
          </button>
        )}
      </div>
      <ul className="space-y-2">
        {nhaps.map((n) => {
          const anhKey = (n.payload as { anh_key?: string }).anh_key;
          const xemTruoc = (n.payload as { xem_truoc?: { ma: string; tong: number }[] }).xem_truoc;
          return (
            <li key={n.id} className="rounded-xl bg-white p-3 shadow-sm">
              <p className="text-xs font-medium uppercase tracking-wide text-stone-500">{NHAN[n.loai] || n.loai}</p>
              <p className="mt-0.5">{n.mo_ta}</p>
              {xemTruoc && (
                <div className="mt-1 flex flex-wrap gap-x-4 gap-y-0.5 text-sm text-stone-600">
                  {xemTruoc.map((x) => (
                    <span key={x.ma}>
                      {x.ma}: <b>{vnd(x.tong)}</b>
                    </span>
                  ))}
                </div>
              )}
              {n.canh_bao.map((c) => (
                <p key={c.ma + c.thong_diep} className={`mt-1 text-sm ${c.muc === "loi" ? "text-red-700" : "text-amber-700"}`}>
                  {c.muc === "loi" ? "⛔" : "⚠️"} {c.thong_diep}
                </p>
              ))}
              <div className="mt-2 flex gap-2">
                <button
                  onClick={() => lam(n.id, "duyet")}
                  disabled={!!dangXuLy}
                  className="rounded-lg bg-teal-700 px-4 py-1.5 text-sm font-medium text-white disabled:opacity-50"
                >
                  {dangXuLy === n.id ? "…" : "Duyệt"}
                </button>
                <button
                  onClick={() => lam(n.id, "huy")}
                  disabled={!!dangXuLy}
                  className="rounded-lg border border-stone-300 px-4 py-1.5 text-sm disabled:opacity-50"
                >
                  Bỏ
                </button>
                {anhKey && (
                  <button onClick={() => xemAnh(anhKey)} className="ml-auto text-sm text-teal-700 underline">
                    Xem ảnh
                  </button>
                )}
              </div>
            </li>
          );
        })}
      </ul>
      {loi && <p className="mt-2 text-sm text-red-600">{loi}</p>}
      {anhMo && (
        <div className="fixed inset-0 z-50 grid place-items-center bg-black/70 p-4" onClick={() => setAnhMo(null)}>
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={anhMo} alt="Ảnh đồng hồ" className="max-h-[90vh] max-w-full rounded-xl" />
        </div>
      )}
    </section>
  );
}

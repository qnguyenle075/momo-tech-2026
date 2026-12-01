"use client";

// Trợ lý: mỗi cuộc trò chuyện là một phiên riêng (AI chỉ nhớ lịch sử của phiên đang mở).
// Máy tính: danh sách cuộc trò chuyện ở cột trái. Điện thoại: mở bằng nút "Lịch sử" ở đầu khung chat.

import { History, LoaderCircle, MessageSquarePlus, Trash2, X } from "lucide-react";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import ChatPanel from "@/components/ChatPanel";
import { Card, cn } from "@/components/ui";
import { api } from "@/lib/api";
import { tongHop, useNhaTro } from "@/lib/nha-tro";
import type { Phien, TinNhan } from "@/lib/types";

function thoiGian(iso: string): string {
  const d = new Date(iso);
  const hom_nay = new Date().toDateString() === d.toDateString();
  return hom_nay
    ? d.toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" })
    : d.toLocaleDateString("vi-VN", { day: "2-digit", month: "2-digit" });
}

function DanhSach({
  ds,
  dangMo,
  chon,
  moi,
  xoa,
}: {
  ds: Phien[] | null;
  dangMo: string | null;
  chon: (id: string) => void;
  moi: () => void;
  xoa: (p: Phien) => void;
}) {
  return (
    <div className="flex h-full flex-col">
      <div className="p-3">
        <button
          onClick={moi}
          className="nut-the nut-muc flex min-h-11 w-full items-center justify-center gap-2 rounded-[8px] px-3 text-[15px] font-medium"
        >
          <MessageSquarePlus className="h-4 w-4" /> Cuộc trò chuyện mới
        </button>
      </div>
      <ul className="flex-1 space-y-0.5 overflow-y-auto px-3 pb-3">
        {ds === null ? (
          <li className="flex justify-center py-6 text-muc-3">
            <LoaderCircle className="h-5 w-5 animate-spin" />
          </li>
        ) : ds.length === 0 ? (
          <li className="px-2 py-4 text-center text-sm text-muc-3">Chưa có cuộc trò chuyện nào</li>
        ) : (
          ds.map((p) => (
            <li key={p.id} className="group relative">
              <button
                onClick={() => chon(p.id)}
                className={cn(
                  "w-full rounded-[8px] py-2.5 pl-3 pr-9 text-left",
                  p.id === dangMo ? "bg-bien-50 ring-1 ring-bien-200" : "hover:bg-mat-2",
                )}
              >
                <span className={cn("block truncate text-[15px]", p.id === dangMo ? "font-semibold text-bien-900" : "text-muc-2")}>
                  {p.tieu_de}
                </span>
                <span className="text-xs text-muc-3">{thoiGian(p.cap_nhat_luc)}</span>
              </button>
              <button
                title="Xóa cuộc trò chuyện này"
                onClick={() => xoa(p)}
                className="absolute right-1 top-1/2 grid h-7 w-7 -translate-y-1/2 place-items-center rounded-md text-muc-3 hover:bg-dau-nen hover:text-dau sm:opacity-0 sm:group-hover:opacity-100"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </li>
          ))
        )}
      </ul>
    </div>
  );
}

export default function TroLy() {
  const { state, taiLai } = useNhaTro();
  const router = useRouter();
  const [ds, setDs] = useState<Phien[] | null>(null);
  const [dangMo, setDangMo] = useState<string | null>(null); // cuộc trò chuyện đang hiện; null = mới
  // Khóa để dựng lại khung chat chỉ khi CHỌN cuộc trò chuyện khác (không phải khi cuộc trò chuyện mới vừa có mã)
  const [khung, setKhung] = useState<{ khoa: number; phien: string | null; tin: TinNhan[] } | null>(null);
  const [moDsDienThoai, setMoDsDienThoai] = useState(false);
  const [loi, setLoi] = useState("");

  const taiDs = useCallback(() => api<{ phien: Phien[] }>("/api/phien").then((r) => setDs(r.phien)), []);

  const mo = useCallback(async (id: string | null) => {
    setMoDsDienThoai(false);
    setLoi("");
    if (id === null) {
      setDangMo(null);
      setKhung((k) => ({ khoa: (k?.khoa ?? 0) + 1, phien: null, tin: [] }));
      return;
    }
    try {
      const p = await api<{ id: string; tin: TinNhan[] }>(`/api/phien/${id}`);
      setDangMo(id);
      setKhung((k) => ({ khoa: (k?.khoa ?? 0) + 1, phien: id, tin: p.tin }));
    } catch (e) {
      setLoi((e as Error).message);
    }
  }, []);

  // Lần đầu: mở cuộc trò chuyện gần nhất (nếu có), không thì cuộc trò chuyện mới
  useEffect(() => {
    let huy = false;
    api<{ phien: Phien[] }>("/api/phien")
      .then((r) => {
        if (huy) return;
        setDs(r.phien);
        return mo(r.phien[0]?.id ?? null);
      })
      .catch((e) => !huy && setLoi((e as Error).message));
    return () => {
      huy = true;
    };
  }, [mo]);

  async function xoa(p: Phien) {
    if (!confirm(`Xóa cuộc trò chuyện "${p.tieu_de}"? Phòng, chỉ số, hóa đơn, bản nháp vẫn giữ nguyên.`)) return;
    await api(`/api/phien/${p.id}/xoa`, { body: {} });
    const con = (ds || []).filter((x) => x.id !== p.id);
    setDs(con);
    if (p.id === dangMo) await mo(null);
  }

  const danhSach = <DanhSach ds={ds} dangMo={dangMo} chon={mo} moi={() => mo(null)} xoa={xoa} />;

  return (
    <div className="grid flex-1 gap-5 lg:grid-cols-[300px_minmax(0,1fr)]">
      <Card className="hidden h-[calc(100dvh-5rem)] overflow-hidden lg:block">{danhSach}</Card>

      {moDsDienThoai && (
        <div className="fixed inset-0 z-40 bg-muc/40 lg:hidden" onClick={() => setMoDsDienThoai(false)}>
          <div className="absolute inset-y-0 left-0 w-[85%] max-w-xs bg-giay shadow-xl" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center justify-between border-b border-vach px-3 py-2">
              <p className="font-semibold">Cuộc trò chuyện</p>
              <button title="Đóng" onClick={() => setMoDsDienThoai(false)} className="grid h-8 w-8 place-items-center rounded-md hover:bg-mat-2">
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="h-[calc(100%-3rem)]">{danhSach}</div>
          </div>
        </div>
      )}

      <div className="min-w-0">
        {loi && <p className="mb-2 text-sm text-dau">{loi}</p>}
        {khung ? (
          <ChatPanel
            key={khung.khoa}
            state={state}
            onXong={taiLai}
            soNhap={tongHop(state).soNhap}
            moDuyet={() => router.push("/app/duyet")}
            phienId={khung.phien}
            tinBanDau={khung.tin}
            onPhien={(id) => {
              setDangMo(id);
              taiDs();
            }}
            dauKhung={
              <>
                <button
                  title="Các cuộc trò chuyện"
                  onClick={() => setMoDsDienThoai(true)}
                  className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-xs font-medium text-muc-2 hover:bg-mat-2 lg:hidden"
                >
                  <History className="h-4 w-4" /> Lịch sử
                </button>
                <button
                  title="Cuộc trò chuyện mới"
                  onClick={() => mo(null)}
                  className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-xs font-medium text-bien-700 hover:bg-bien-50 lg:hidden"
                >
                  <MessageSquarePlus className="h-4 w-4" /> Mới
                </button>
              </>
            }
          />
        ) : (
          <Card className="grid h-[calc(100dvh-12.5rem)] place-items-center lg:h-[calc(100dvh-5rem)]">
            <LoaderCircle className="h-6 w-6 animate-spin text-muc-3" />
          </Card>
        )}
      </div>
    </div>
  );
}

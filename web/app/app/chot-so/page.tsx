"use client";

import { Camera, ClipboardCheck, Keyboard, LoaderCircle } from "lucide-react";
import Link from "next/link";
import { useRef, useState } from "react";
import Markdown from "@/components/Markdown";
import { Button, CongTo, PhongTag, TieuDe, cn } from "@/components/ui";
import { api, taiAnh } from "@/lib/api";
import { tenKy } from "@/lib/format";
import { thuNhoAnh } from "@/lib/image";
import { tongHop, useNhaTro } from "@/lib/nha-tro";
import type { ChatKetQua, Phong } from "@/lib/types";

// Ảnh công tơ thật; kịch bản thử nghiệm "co_du_lieu" đã chỉnh chỉ số kỳ trước của P2/P3/P4 cho khớp
const ANH_MAU: Record<string, string> = { P2: "/mau/dien-p2.jpg", P3: "/mau/dien-p3.jpg", P4: "/mau/dien-p4.jpg" };

type KetQua = { dang: boolean; text?: string; soNhap?: number; loi?: boolean };

function DongPhong({ p, anhMau }: { p: Phong; anhMau?: string }) {
  const { taiLai } = useNhaTro();
  const chon = useRef<HTMLInputElement>(null);
  const [kq, setKq] = useState<KetQua>({ dang: false });
  const [go, setGo] = useState(false);
  const [so, setSo] = useState("");
  const so_phong = p.ma.slice(1);

  async function gui(body: { text: string; anh?: string[] }) {
    setKq({ dang: true });
    try {
      const r = await api<ChatKetQua>("/api/chat", { body });
      setKq({ dang: false, text: r.tra_loi, soNhap: r.ban_nhap.length });
      await taiLai();
    } catch (e) {
      setKq({ dang: false, text: (e as Error).message, loi: true });
    }
  }

  async function guiAnh(blob: Blob) {
    setKq({ dang: true });
    try {
      const key = await taiAnh(await thuNhoAnh(new File([blob], "cong-to.jpg", { type: "image/jpeg" })));
      // Gửi kèm đúng một phòng → hệ thống ghép ảnh với phòng chắc chắn, không phải đoán
      await gui({ text: `phòng ${so_phong}`, anh: [key] });
    } catch (e) {
      setKq({ dang: false, text: (e as Error).message, loi: true });
    }
  }

  const daChot = p.chi_so.dien != null;
  return (
    <li className="py-4">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-3">
        <PhongTag ma={p.ma} />
        <div className="min-w-0 flex-1 basis-40">
          <p className="font-medium">{p.ten_nguoi_thue}</p>
          <p className="flex flex-wrap items-center gap-2 text-sm text-stone-600">
            Kỳ trước <CongTo so={p.chi_so_truoc.dien} nho />
          </p>
        </div>
        {daChot ? (
          <div className="flex items-center gap-2">
            <CongTo so={p.chi_so.dien} />
            <span className="text-sm text-stone-600">+{(p.chi_so.dien ?? 0) - p.chi_so_truoc.dien} số</span>
          </div>
        ) : (
          <div className="flex flex-wrap gap-2">
            <input
              ref={chon}
              type="file"
              accept="image/*"
              capture="environment"
              hidden
              onChange={(e) => {
                const f = e.target.files?.[0];
                e.target.value = "";
                if (f) guiAnh(f);
              }}
            />
            <Button onClick={() => chon.current?.click()} disabled={kq.dang}>
              {kq.dang ? <LoaderCircle className="h-4 w-4 animate-spin" /> : <Camera className="h-4 w-4" />}
              Chụp công tơ
            </Button>
            <Button variant="secondary" onClick={() => setGo((g) => !g)} disabled={kq.dang}>
              <Keyboard className="h-4 w-4" /> Gõ số
            </Button>
            {anhMau && (
              <Button variant="ghost" onClick={async () => guiAnh(await (await fetch(anhMau)).blob())} disabled={kq.dang}>
                Dùng ảnh mẫu
              </Button>
            )}
          </div>
        )}
      </div>

      {go && !daChot && (
        <form
          className="mt-3 flex flex-wrap items-center gap-2 sm:pl-15"
          onSubmit={(e) => {
            e.preventDefault();
            if (so) gui({ text: `điện phòng ${so_phong} là ${so}` });
          }}
        >
          <label htmlFor={`so-${p.ma}`} className="text-sm text-stone-600">
            Chỉ số điện (chỉ các ô trắng)
          </label>
          <input
            id={`so-${p.ma}`}
            inputMode="numeric"
            pattern="[0-9]*"
            value={so}
            onChange={(e) => setSo(e.target.value.replace(/\D/g, ""))}
            className="w-32 rounded-md border border-stone-300 px-3 py-2 font-bien text-xl font-semibold tracking-wider outline-none focus:border-bien-700 focus:ring-1 focus:ring-bien-700"
            placeholder={String(p.chi_so_truoc.dien)}
          />
          <Button variant="dark" disabled={!so || kq.dang}>
            Ghi
          </Button>
        </form>
      )}

      {kq.dang && <p className="mt-3 text-sm text-stone-600 sm:pl-15">Đang đọc công tơ (đọc 2 lần để đối chiếu), khoảng 10–20 giây…</p>}
      {kq.text && !kq.dang && (
        <div className={cn("mt-3 rounded-md border-l-4 px-3 py-2 text-[15px] sm:ml-15", kq.loi ? "border-dau bg-red-50" : "border-bien-700 bg-bien-50")}>
          <Markdown text={kq.text} />
          {!!kq.soNhap && (
            <Link href="/app/duyet" className="mt-2 inline-flex items-center gap-1 font-medium text-bien-700 underline">
              <ClipboardCheck className="h-4 w-4" /> Xem và duyệt
            </Link>
          )}
        </div>
      )}
    </li>
  );
}

export default function ChotSo() {
  const { state } = useNhaTro();
  const t = tongHop(state);
  const dangO = state.phong.filter((p) => p.ten_nguoi_thue);
  const chua = dangO.filter((p) => p.chi_so.dien == null);
  const roi = dangO.filter((p) => p.chi_so.dien != null);
  const coAnhMau = state.nha_tro.kich_ban === "co_du_lieu";

  return (
    <>
      <TieuDe ten="Chốt số" mo_ta={`Công tơ điện ${tenKy(state.ky_hien_tai).toLowerCase()} · đã chốt ${t.daChot}/${dangO.length} phòng`} />
      <p className="mb-2 text-[15px] text-stone-700">
        Bấm <b>Chụp công tơ</b> ở đúng phòng đó, chụp gần và thẳng dải số. Ảnh mờ hoặc số lạ so với kỳ trước, trợ lý sẽ hỏi lại thay vì đoán.
      </p>
      {dangO.length === 0 ? (
        <p className="py-8 text-stone-600">Chưa có phòng nào có người ở.</p>
      ) : (
        <>
          {chua.length > 0 && (
            <ul className="divide-y divide-stone-200 border-y border-stone-200">
              {chua.map((p) => (
                <DongPhong key={p.ma} p={p} anhMau={coAnhMau ? ANH_MAU[p.ma] : undefined} />
              ))}
            </ul>
          )}
          {roi.length > 0 && (
            <>
              <h2 className="mt-8 font-bien text-2xl font-semibold">Đã chốt</h2>
              <ul className="divide-y divide-stone-200 border-y border-stone-200">
                {roi.map((p) => (
                  <DongPhong key={p.ma} p={p} />
                ))}
              </ul>
            </>
          )}
        </>
      )}
    </>
  );
}

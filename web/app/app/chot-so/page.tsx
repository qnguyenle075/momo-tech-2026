"use client";

import { Camera, ClipboardCheck, Keyboard } from "lucide-react";
import Link from "next/link";
import { useRef, useState } from "react";
import Markdown from "@/components/Markdown";
import { Button, CongTo, PhongTag, TieuDe, cn } from "@/components/ui";
import { api, taiAnh } from "@/lib/api";
import { tenKy } from "@/lib/format";
import { thuNhoAnh } from "@/lib/image";
import { daChotDu, loaiCanChot, tongHop, useNhaTro } from "@/lib/nha-tro";
import type { ChatKetQua, LoaiChiSo, Phong } from "@/lib/types";

// Ảnh công tơ điện thật; kịch bản thử nghiệm "co_du_lieu" đã chỉnh chỉ số kỳ trước của P2/P3/P4 cho khớp
const ANH_MAU: Record<string, string> = { P2: "/mau/dien-p2.jpg", P3: "/mau/dien-p3.jpg", P4: "/mau/dien-p4.jpg" };
const TEN: Record<LoaiChiSo, string> = { dien: "Điện", nuoc: "Nước" };
const DON_VI: Record<LoaiChiSo, string> = { dien: "số", nuoc: "khối" };

type KetQua = { dang: boolean; text?: string; soNhap?: number; loi?: boolean };

const O_NHAP =
  "w-32 rounded-md border border-stone-300 px-3 py-2 font-bien text-xl font-semibold tracking-wider outline-none focus:border-bien-700 focus:ring-1 focus:ring-bien-700";

/** Một dòng chỉ số (điện hoặc nước) của một phòng. */
function DongChiSo({ p, loai, gui, dang, anhMau }: { p: Phong; loai: LoaiChiSo; gui: (b: { text: string; anh?: string[] }) => Promise<void>; dang: boolean; anhMau?: string }) {
  const chon = useRef<HTMLInputElement>(null);
  const [mo, setMo] = useState<"" | "moi" | "dau">("");
  const [so, setSo] = useState("");
  const soPhong = p.ma.slice(1);
  const moc = p.chi_so_truoc[loai];
  const nay = p.chi_so[loai];
  const ten = TEN[loai].toLowerCase();

  async function guiAnh(blob: Blob) {
    const key = await taiAnh(await thuNhoAnh(new File([blob], "cong-to.jpg", { type: "image/jpeg" })));
    // Gửi kèm đúng một phòng → hệ thống ghép ảnh với phòng chắc chắn, không phải đoán
    await gui({ text: `${ten} phòng ${soPhong}`, anh: [key] });
  }

  return (
    <div className="py-2">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
        <span className="w-12 text-sm font-semibold">{TEN[loai]}</span>
        <span className="flex items-center gap-2 text-sm text-stone-600">
          Kỳ trước
          {moc == null ? <span className="font-medium text-dau">chưa có chỉ số đầu</span> : <CongTo so={moc} nho />}
        </span>
        <span className="flex-1" />
        {nay != null ? (
          <span className="flex items-center gap-2">
            <CongTo so={nay} />
            {moc != null && (
              <span className="whitespace-nowrap text-sm text-stone-600">
                +{nay - moc} {DON_VI[loai]}
              </span>
            )}
          </span>
        ) : moc == null ? (
          <Button size="sm" variant="secondary" onClick={() => setMo(mo === "dau" ? "" : "dau")} disabled={dang}>
            Nhập chỉ số đầu
          </Button>
        ) : (
          <span className="flex flex-wrap gap-2">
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
            <Button size="sm" onClick={() => chon.current?.click()} disabled={dang}>
              <Camera className="h-4 w-4" /> Chụp
            </Button>
            <Button size="sm" variant="secondary" onClick={() => setMo(mo === "moi" ? "" : "moi")} disabled={dang}>
              <Keyboard className="h-4 w-4" /> Gõ số
            </Button>
            {anhMau && (
              <Button size="sm" variant="ghost" onClick={async () => guiAnh(await (await fetch(anhMau)).blob())} disabled={dang}>
                Ảnh mẫu
              </Button>
            )}
          </span>
        )}
      </div>
      {mo && (
        <form
          className="mt-2 flex flex-wrap items-center gap-2 sm:pl-16"
          onSubmit={(e) => {
            e.preventDefault();
            if (!so) return;
            gui({ text: mo === "dau" ? `chỉ số đầu ${ten} phòng ${soPhong} là ${so}` : `${ten} phòng ${soPhong} là ${so}` });
            setMo("");
            setSo("");
          }}
        >
          <label htmlFor={`so-${p.ma}-${loai}`} className="text-sm text-stone-600">
            {mo === "dau" ? `Chỉ số ${ten} lúc bắt đầu (hoặc tháng trước)` : `Chỉ số ${ten} kỳ này`} — chỉ các ô trắng
          </label>
          <input id={`so-${p.ma}-${loai}`} inputMode="numeric" value={so} onChange={(e) => setSo(e.target.value.replace(/\D/g, ""))} className={O_NHAP} />
          <Button size="sm" variant="dark" disabled={!so || dang}>
            Ghi
          </Button>
        </form>
      )}
    </div>
  );
}

function KhoiPhong({ p, loais, anhMau }: { p: Phong; loais: LoaiChiSo[]; anhMau?: string }) {
  const { taiLai } = useNhaTro();
  const [kq, setKq] = useState<KetQua>({ dang: false });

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

  return (
    <li className="py-4">
      <div className="mb-1 flex items-center gap-3">
        <PhongTag ma={p.ma} />
        <p className="font-medium">{p.ten_nguoi_thue}</p>
      </div>
      <div className="divide-y divide-dashed divide-stone-200 sm:pl-14">
        {loais.map((l) => (
          <DongChiSo key={l} p={p} loai={l} gui={gui} dang={kq.dang} anhMau={l === "dien" ? anhMau : undefined} />
        ))}
      </div>
      {kq.dang && <p className="mt-2 text-sm text-stone-600 sm:pl-14">Đang xử lý… đọc ảnh công tơ mất khoảng 10–20 giây.</p>}
      {kq.text && !kq.dang && (
        <div className={cn("mt-2 rounded-md border-l-4 px-3 py-2 text-[15px] sm:ml-14", kq.loi ? "border-dau bg-red-50" : "border-bien-700 bg-bien-50")}>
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
  const loais = loaiCanChot(state);
  const dangO = state.phong.filter((p) => p.ten_nguoi_thue);
  const chua = dangO.filter((p) => !daChotDu(state, p));
  const roi = dangO.filter((p) => daChotDu(state, p));
  const coAnhMau = state.nha_tro.kich_ban === "co_du_lieu";

  return (
    <>
      <TieuDe
        ten="Chốt số"
        mo_ta={`${loais.length > 1 ? "Điện và nước" : "Công tơ điện"} ${tenKy(state.ky_hien_tai).toLowerCase()} · đã chốt đủ ${t.daChot}/${dangO.length} phòng`}
      />
      <p className="mb-2 text-[15px] text-stone-700">
        Bấm <b>Chụp</b> ở đúng phòng và đúng loại, chụp gần và thẳng dải số. Ảnh mờ hoặc số lạ so với kỳ trước, trợ lý sẽ hỏi lại thay vì đoán.
        {loais.length === 1 && " Nước đang tính theo người nên không cần chốt đồng hồ nước."}
      </p>
      {dangO.length === 0 ? (
        <p className="py-8 text-stone-600">Chưa có phòng nào có người ở.</p>
      ) : (
        <>
          {chua.length > 0 && (
            <ul className="divide-y divide-stone-200 border-y border-stone-200">
              {chua.map((p) => (
                <KhoiPhong key={p.ma} p={p} loais={loais} anhMau={coAnhMau ? ANH_MAU[p.ma] : undefined} />
              ))}
            </ul>
          )}
          {roi.length > 0 && (
            <>
              <h2 className="mt-8 font-bien text-2xl font-semibold">Đã chốt đủ</h2>
              <ul className="divide-y divide-stone-200 border-y border-stone-200">
                {roi.map((p) => (
                  <KhoiPhong key={p.ma} p={p} loais={loais} />
                ))}
              </ul>
            </>
          )}
        </>
      )}
    </>
  );
}

"use client";

import { Camera, Check, ClipboardCheck, Copy, ImagePlus, LoaderCircle, NotebookPen, Send, Trash2, X } from "lucide-react";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { api, taiAnh } from "@/lib/api";
import type { ChatKetQua, State } from "@/lib/types";
import { thuNhoAnh } from "@/lib/image";
import Markdown from "./Markdown";
import TheQR from "./TheQR";
import { Card, cn } from "./ui";

type Tin = { role: "user" | "assistant"; text: string; anh?: string[]; ghiChu?: string; soNhap?: number; loi?: boolean; qr?: string[] };

// Ảnh đồng hồ thật. Kịch bản thử nghiệm co_du_lieu đã chỉnh cho khớp chỉ số kỳ trước của P2/P3/P4,
// nên chỉ hiện ảnh mẫu ở kịch bản đó.
const ANH_MAU = [
  { ten: "Đồng hồ P3", src: "/mau/dien-p3.jpg", text: "phòng 3" },
  { ten: "Đồng hồ P4", src: "/mau/dien-p4.jpg", text: "phòng 4" },
  { ten: "Đồng hồ P2 (hơi mờ)", src: "/mau/dien-p2.jpg", text: "phòng 2" },
];

const GOI_Y = [
  "Ai còn nợ tiền vậy?",
  "Lập hóa đơn tháng này",
  "Phòng 3 trừ 200k tiền sửa vòi nước",
  "Phòng 4 có thêm 1 bạn vào ở, giờ là 3 người",
  "Soạn tin nhắc phòng 2 đóng tiền, nhẹ nhàng thôi",
];

function NutSaoChep({ text }: { text: string }) {
  const [ok, setOk] = useState(false);
  return (
    <button
      title="Sao chép"
      onClick={async () => {
        await navigator.clipboard.writeText(text.replace(/\*\*/g, ""));
        setOk(true);
        setTimeout(() => setOk(false), 1500);
      }}
      className="inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-xs text-stone-400 hover:bg-stone-100 hover:text-stone-700"
    >
      {ok ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
      {ok ? "Đã chép" : "Sao chép"}
    </button>
  );
}

export default function ChatPanel({
  state,
  onXong,
  soNhap,
  moDuyet,
}: {
  state: State;
  onXong: () => Promise<void>;
  soNhap: number;
  moDuyet: () => void;
}) {
  const [tins, setTins] = useState<Tin[]>(() => state.chat.map((t) => ({ role: t.role, text: t.text, qr: t.qr })));
  const [text, setText] = useState("");
  const [anh, setAnh] = useState<{ file: File; xem: string }[]>([]);
  const [dangGui, setDangGui] = useState(false);
  const [dangDocAnh, setDangDocAnh] = useState(false);
  const coAnhMau = state.nha_tro.kich_ban === "co_du_lieu";

  async function dungAnhMau(m: (typeof ANH_MAU)[number]) {
    const blob = await (await fetch(m.src)).blob();
    const file = new File([blob], m.src.split("/").pop()!, { type: "image/jpeg" });
    setAnh((a) => [...a, { file, xem: URL.createObjectURL(file) }].slice(0, 6));
    setText((t) => (t.trim() ? `${t}, ${m.text}` : m.text));
    oNhap.current?.focus();
  }
  const cuoi = useRef<HTMLDivElement>(null);
  const chonAnh = useRef<HTMLInputElement>(null);
  const oNhap = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    cuoi.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [tins, dangGui]);

  async function gui(noiDung = text) {
    if (dangGui || (!noiDung.trim() && anh.length === 0)) return;
    const anhGui = anh;
    setTins((t) => [...t, { role: "user", text: noiDung, anh: anhGui.map((a) => a.xem) }]);
    setText("");
    setAnh([]);
    setDangGui(true);
    setDangDocAnh(anhGui.length > 0);
    try {
      const keys = await Promise.all(anhGui.map(async (a) => taiAnh(await thuNhoAnh(a.file))));
      const r = await api<ChatKetQua>("/api/chat", { body: { text: noiDung, anh: keys } });
      const docAnh = Object.values(r.anh || {})
        .map((d, i) =>
          d.can_chup_lai
            ? `Ảnh ${i + 1}: chưa đọc chắc${d.goi_y?.length ? ` (AI thấy ${d.goi_y.map((x) => x.toLocaleString("vi-VN")).join(" / ")})` : ""}`
            : d.chi_so != null
            ? `Ảnh ${i + 1}: đọc được ${d.chi_so.toLocaleString("vi-VN")} (tin cậy ${Math.round((d.do_tin_cay || 0) * 100)}%)`
            : d.so_tien != null
              ? `Ảnh ${i + 1}: biên lai ${d.so_tien.toLocaleString("vi-VN")}đ`
              : `Ảnh ${i + 1}: không đọc được số`,
        )
        .join(" · ");
      setTins((t) => [...t, { role: "assistant", text: r.tra_loi, ghiChu: docAnh || undefined, soNhap: r.ban_nhap.length, qr: r.qr }]);
      await onXong();
    } catch (e) {
      setTins((t) => [...t, { role: "assistant", text: (e as Error).message, loi: true }]);
    } finally {
      setDangGui(false);
      setDangDocAnh(false);
    }
  }

  return (
    <Card className="flex h-[calc(100dvh-12.5rem)] flex-col overflow-hidden lg:h-[calc(100dvh-10rem)]">
      <div className="flex items-center gap-3 border-b border-stone-100 px-4 py-3">
        <span className="grid h-9 w-9 place-items-center rounded-md bg-bien-700 text-white">
          <NotebookPen className="h-[18px] w-[18px]" />
        </span>
        <div className="min-w-0">
          <p className="font-semibold leading-tight">Trợ lý AI</p>
          <p className="truncate text-xs text-stone-500">Gửi ảnh đồng hồ kèm tên phòng, hoặc nhắn yêu cầu</p>
        </div>
        {tins.length > 0 && (
          <button
            title="Xóa cuộc trò chuyện (dữ liệu nhà trọ giữ nguyên). Dùng khi trợ lý cứ lặp lại câu cũ."
            disabled={dangGui}
            onClick={async () => {
              if (!confirm("Xóa cuộc trò chuyện? Phòng, chỉ số, hóa đơn, bản nháp vẫn giữ nguyên.")) return;
              await api("/api/chat/xoa", { body: {} });
              setTins([]);
            }}
            className="ml-auto inline-flex shrink-0 items-center gap-1 rounded-md px-2 py-1 text-xs font-medium text-stone-500 hover:bg-stone-100 hover:text-stone-800 disabled:opacity-50"
          >
            <Trash2 className="h-3.5 w-3.5" /> Xóa trò chuyện
          </button>
        )}
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto bg-stone-50/60 px-3 py-4 sm:px-4">
        {tins.length === 0 && (
          <div className="mx-auto max-w-sm pt-4 text-center">
            <span className="mx-auto grid h-14 w-14 place-items-center rounded-2xl bg-bien-50 text-bien-700">
              <Camera className="h-7 w-7" />
            </span>
            <p className="mt-3 font-semibold">Nhắn trợ lý như nhắn tin</p>
            <ol className="mt-3 space-y-2 text-left text-sm text-stone-600">
              {[
                <>Chốt số điện: vào trang <Link href="/app/chot-so" className="font-medium text-bien-700 underline">Chốt số</Link>, chụp công tơ ở từng phòng. Hoặc gửi ảnh ở đây kèm <b>“phòng 1”</b>.</>,
                <>Mọi thay đổi trợ lý soạn ra nằm ở trang <b>Chờ duyệt</b>, bạn bấm Duyệt mới có hiệu lực.</>,
                <>Nhắn <b>“lập hóa đơn tháng này”</b> và gửi link cho người thuê.</>,
              ].map((c, i) => (
                <li key={i} className="flex gap-2.5 rounded-xl bg-white p-2.5 ring-1 ring-stone-900/5">
                  <span className="grid h-5 w-5 shrink-0 place-items-center rounded-full bg-bien-700 text-[11px] font-bold text-white">{i + 1}</span>
                  <span>{c}</span>
                </li>
              ))}
            </ol>
            {coAnhMau && (
              <>
                <p className="mt-4 text-sm font-medium text-stone-600">Không có đồng hồ ở đây? Thử ảnh thật:</p>
                <div className="mt-2 flex flex-wrap justify-center gap-2">
                  {ANH_MAU.map((m) => (
                    <button
                      key={m.src}
                      onClick={() => dungAnhMau(m)}
                      className="flex items-center gap-2 rounded-xl bg-white p-1.5 pr-3 text-sm font-medium ring-1 ring-stone-900/10 hover:ring-bien-600"
                    >
                      {/* eslint-disable-next-line @next/next/no-img-element */}
                      <img src={m.src} alt="" className="h-9 w-9 rounded-lg object-cover" />
                      {m.ten}
                    </button>
                  ))}
                </div>
              </>
            )}
          </div>
        )}

        {tins.map((t, i) =>
          t.role === "user" ? (
            <div key={i} className="flex justify-end">
              <div className="max-w-[85%] rounded-lg rounded-br-sm bg-bien-700 px-3.5 py-2 text-[15px] text-white shadow-sm">
                {t.anh && t.anh.length > 0 && (
                  <div className="mb-2 flex flex-wrap gap-1.5">
                    {t.anh.map((src) => (
                      // eslint-disable-next-line @next/next/no-img-element
                      <img key={src} src={src} alt="" className="h-20 w-20 rounded-lg object-cover ring-1 ring-white/30" />
                    ))}
                  </div>
                )}
                <span className="whitespace-pre-wrap">{t.text}</span>
              </div>
            </div>
          ) : (
            <div key={i} className="flex gap-2">
              <span className="mt-0.5 grid h-7 w-7 shrink-0 place-items-center rounded-md bg-bien-700 text-white">
                <NotebookPen className="h-3.5 w-3.5" />
              </span>
              <div className="min-w-0 max-w-[88%]">
                <div
                  className={cn(
                    "rounded-lg rounded-tl-sm px-3.5 py-2.5 text-[15px] leading-relaxed ring-1",
                    t.loi ? "bg-red-50 text-red-800 ring-red-200" : "bg-white ring-stone-900/5",
                  )}
                >
                  <Markdown text={t.text} />
                  {t.ghiChu && <p className="mt-2 rounded-lg bg-stone-50 px-2 py-1 text-xs text-stone-500">{t.ghiChu}</p>}
                </div>
                {t.qr?.map((m) => <TheQR key={m} maHd={m} />)}
                <div className="mt-1 flex items-center gap-1">
                  {!t.loi && <NutSaoChep text={t.text} />}
                  {!!t.soNhap && (
                    <button
                      onClick={moDuyet}
                      className="inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-xs font-medium text-amber-700 hover:bg-amber-50"
                    >
                      <ClipboardCheck className="h-3.5 w-3.5" /> {t.soNhap} bản nháp chờ duyệt
                    </button>
                  )}
                </div>
              </div>
            </div>
          ),
        )}

        {dangGui && (
          <div className="flex gap-2">
            <span className="grid h-7 w-7 place-items-center rounded-md bg-bien-700 text-white">
              <NotebookPen className="h-3.5 w-3.5" />
            </span>
            <div className="flex items-center gap-2 rounded-lg rounded-tl-sm bg-white px-4 py-3 ring-1 ring-stone-900/5">
              <span className="flex gap-1">
                {[0, 1, 2].map((d) => (
                  <span key={d} className="h-1.5 w-1.5 animate-bounce rounded-full bg-stone-400" style={{ animationDelay: `${d * 0.15}s` }} />
                ))}
              </span>
              {dangDocAnh && <span className="text-sm text-stone-500">Đang đọc ảnh đồng hồ (2 lần để đối chiếu) · 10–20 giây</span>}
            </div>
          </div>
        )}
        <div ref={cuoi} />
      </div>

      <div className="border-t border-stone-100 bg-white p-3">
        {soNhap > 0 && (
          <button
            onClick={moDuyet}
            className="mb-2 flex w-full items-center justify-center gap-1.5 rounded-xl bg-amber-50 py-1.5 text-sm font-medium text-amber-800 ring-1 ring-amber-200"
          >
            <ClipboardCheck className="h-4 w-4" /> {soNhap} bản nháp đang chờ bạn duyệt
          </button>
        )}
        <div className="-mx-3 mb-2 flex gap-1.5 overflow-x-auto px-3 [scrollbar-width:none]">
          {coAnhMau &&
            tins.length > 0 &&
            ANH_MAU.map((m) => (
              <button
                key={m.src}
                disabled={dangGui}
                onClick={() => dungAnhMau(m)}
                className="inline-flex items-center gap-1 whitespace-nowrap rounded-full bg-bien-50 px-3 py-1.5 text-xs font-medium text-bien-800 hover:bg-bien-100 disabled:opacity-50"
              >
                <ImagePlus className="h-3.5 w-3.5" /> {m.ten}
              </button>
            ))}
          {GOI_Y.map((g) => (
            <button
              key={g}
              disabled={dangGui}
              onClick={() => gui(g)}
              className="whitespace-nowrap rounded-full bg-stone-100 px-3 py-1.5 text-xs font-medium text-stone-700 hover:bg-stone-200 disabled:opacity-50"
            >
              {g}
            </button>
          ))}
        </div>
        {anh.length > 0 && (
          <div className="mb-2 flex gap-2">
            {anh.map((a) => (
              <div key={a.xem} className="relative">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={a.xem} alt="" className="h-16 w-16 rounded-xl object-cover ring-1 ring-stone-900/10" />
                <button
                  title="Bỏ ảnh"
                  className="absolute -right-1.5 -top-1.5 grid h-5 w-5 place-items-center rounded-full bg-stone-900 text-white"
                  onClick={() => setAnh(anh.filter((x) => x !== a))}
                >
                  <X className="h-3 w-3" />
                </button>
              </div>
            ))}
          </div>
        )}
        <form
          className="flex items-end gap-2 rounded-2xl bg-stone-50 p-1.5 ring-1 ring-stone-200 focus-within:ring-2 focus-within:ring-bien-600"
          onSubmit={(e) => {
            e.preventDefault();
            gui();
          }}
        >
          <input
            ref={chonAnh}
            type="file"
            accept="image/*"
            multiple
            hidden
            onChange={(e) => {
              const files = Array.from(e.target.files || []).slice(0, 6 - anh.length);
              setAnh([...anh, ...files.map((file) => ({ file, xem: URL.createObjectURL(file) }))]);
              e.target.value = "";
              oNhap.current?.focus();
            }}
          />
          <button
            type="button"
            title="Đính kèm ảnh đồng hồ / biên lai"
            onClick={() => chonAnh.current?.click()}
            className="grid h-10 w-10 shrink-0 place-items-center rounded-xl text-stone-500 hover:bg-white hover:text-bien-700"
          >
            <ImagePlus className="h-5 w-5" />
          </button>
          <textarea
            ref={oNhap}
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                gui();
              }
            }}
            rows={1}
            placeholder={anh.length ? "Ảnh của phòng nào? vd: lần lượt phòng 1, 2" : "Nhắn cho trợ lý…"}
            className="max-h-32 min-h-10 flex-1 resize-none bg-transparent px-1 py-2 text-[15px] outline-none placeholder:text-stone-400"
          />
          <button
            disabled={dangGui || (!text.trim() && anh.length === 0)}
            title="Gửi"
            className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-bien-700 text-white shadow-sm hover:bg-bien-800 disabled:bg-stone-300"
          >
            {dangGui ? <LoaderCircle className="h-5 w-5 animate-spin" /> : <Send className="h-4.5 w-4.5" />}
          </button>
        </form>
      </div>
    </Card>
  );
}

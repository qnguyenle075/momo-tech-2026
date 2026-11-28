"use client";

import { useEffect, useRef, useState } from "react";
import { api, taiAnh, type ChatKetQua, type State } from "@/lib/api";
import { thuNhoAnh } from "@/lib/image";

type Tin = { role: "user" | "assistant"; text: string; anh?: string[]; ghiChu?: string };

const GOI_Y = [
  "Ai còn nợ tiền vậy?",
  "Lập hóa đơn tháng này",
  "Phòng 3 trừ 200k tiền sửa vòi nước",
  "Phòng 4 có thêm 1 bạn vào ở, giờ là 3 người",
  "Soạn tin nhắc phòng 2 đóng tiền, nhẹ nhàng thôi",
];

export default function ChatPanel({ state, onXong }: { state: State; onXong: () => Promise<void> }) {
  const [tins, setTins] = useState<Tin[]>(() => state.chat.map((t) => ({ role: t.role, text: t.text })));
  const [text, setText] = useState("");
  const [anh, setAnh] = useState<{ file: File; xem: string }[]>([]);
  const [dangGui, setDangGui] = useState(false);
  const cuoi = useRef<HTMLDivElement>(null);
  const chonAnh = useRef<HTMLInputElement>(null);

  useEffect(() => {
    cuoi.current?.scrollIntoView({ behavior: "smooth" });
  }, [tins]);

  async function gui(noiDung = text) {
    if (dangGui || (!noiDung.trim() && anh.length === 0)) return;
    const anhGui = anh;
    setTins((t) => [...t, { role: "user", text: noiDung, anh: anhGui.map((a) => a.xem) }]);
    setText("");
    setAnh([]);
    setDangGui(true);
    try {
      const keys = await Promise.all(anhGui.map(async (a) => taiAnh(await thuNhoAnh(a.file))));
      const r = await api<ChatKetQua>("/api/chat", { body: { text: noiDung, anh: keys } });
      const docAnh = Object.entries(r.anh || {})
        .map(([ma, d]) =>
          d.chi_so != null
            ? `${ma}: đọc được ${d.chi_so} (tin cậy ${Math.round((d.do_tin_cay || 0) * 100)}%)`
            : d.so_tien != null
              ? `${ma}: biên lai ${d.so_tien.toLocaleString("vi-VN")}đ`
              : `${ma}: không đọc được số`,
        )
        .join(" · ");
      setTins((t) => [
        ...t,
        {
          role: "assistant",
          text: r.tra_loi,
          ghiChu: [docAnh, r.ban_nhap.length ? `${r.ban_nhap.length} bản nháp chờ duyệt →` : ""].filter(Boolean).join(" · "),
        },
      ]);
      await onXong();
    } catch (e) {
      setTins((t) => [...t, { role: "assistant", text: `⚠️ ${(e as Error).message}` }]);
    } finally {
      setDangGui(false);
    }
  }

  return (
    <section className="flex min-h-[70vh] flex-col rounded-2xl border border-stone-200 bg-white lg:sticky lg:top-20 lg:h-[calc(100vh-6rem)]">
      <div className="border-b border-stone-200 px-4 py-3">
        <p className="font-semibold">Trợ lý AI</p>
        <p className="text-xs text-stone-500">Gửi ảnh đồng hồ kèm tên phòng, hoặc nhắn yêu cầu. Mọi thay đổi đều chờ bạn duyệt.</p>
      </div>

      <div className="flex-1 space-y-3 overflow-y-auto p-4">
        {tins.length === 0 && (
          <div className="rounded-xl bg-teal-50 p-4 text-sm text-teal-900">
            <p className="font-medium">Thử ngay:</p>
            <ol className="mt-1 list-decimal space-y-1 pl-5">
              <li>Bấm 📷, chọn ảnh đồng hồ điện, gõ <b>“phòng 1”</b> rồi gửi.</li>
              <li>Duyệt bản nháp chỉ số ở cột bên phải.</li>
              <li>Nhắn <b>“lập hóa đơn tháng này”</b>.</li>
            </ol>
          </div>
        )}
        {tins.map((t, i) => (
          <div key={i} className={`flex ${t.role === "user" ? "justify-end" : "justify-start"}`}>
            <div
              className={`max-w-[85%] rounded-2xl px-3 py-2 text-[15px] whitespace-pre-wrap ${
                t.role === "user" ? "bg-teal-700 text-white" : "bg-stone-100"
              }`}
            >
              {t.anh && t.anh.length > 0 && (
                <div className="mb-2 flex flex-wrap gap-1">
                  {t.anh.map((src) => (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img key={src} src={src} alt="" className="h-20 w-20 rounded-lg object-cover" />
                  ))}
                </div>
              )}
              {t.text}
              {t.ghiChu && <p className="mt-1 text-xs text-stone-500">{t.ghiChu}</p>}
            </div>
          </div>
        ))}
        {dangGui && <div className="text-sm text-stone-500">AI đang xử lý…</div>}
        <div ref={cuoi} />
      </div>

      <div className="border-t border-stone-200 p-3">
        <div className="mb-2 flex gap-2 overflow-x-auto">
          {GOI_Y.map((g) => (
            <button
              key={g}
              disabled={dangGui}
              onClick={() => gui(g)}
              className="whitespace-nowrap rounded-full border border-stone-300 px-3 py-1 text-xs text-stone-700 hover:bg-stone-100"
            >
              {g}
            </button>
          ))}
        </div>
        {anh.length > 0 && (
          <div className="mb-2 flex gap-2">
            {anh.map((a, i) => (
              <div key={a.xem} className="relative">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={a.xem} alt="" className="h-16 w-16 rounded-lg object-cover" />
                <span className="absolute left-1 top-1 rounded bg-black/60 px-1 text-[10px] text-white">A{i + 1}</span>
                <button
                  className="absolute -right-1 -top-1 h-5 w-5 rounded-full bg-stone-800 text-xs text-white"
                  onClick={() => setAnh(anh.filter((x) => x !== a))}
                >
                  ×
                </button>
              </div>
            ))}
          </div>
        )}
        <form
          className="flex items-end gap-2"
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
            }}
          />
          <button
            type="button"
            title="Đính kèm ảnh"
            onClick={() => chonAnh.current?.click()}
            className="h-11 w-11 shrink-0 rounded-xl border border-stone-300 text-lg hover:bg-stone-100"
          >
            📷
          </button>
          <textarea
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
            className="min-h-11 flex-1 resize-none rounded-xl border border-stone-300 px-3 py-2.5"
          />
          <button disabled={dangGui} className="h-11 shrink-0 rounded-xl bg-teal-700 px-4 font-medium text-white disabled:opacity-50">
            Gửi
          </button>
        </form>
      </div>
    </section>
  );
}

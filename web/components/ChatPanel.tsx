"use client";

import { Camera, Check, ClipboardCheck, Copy, ImagePlus, LoaderCircle, NotebookPen, Send, X } from "lucide-react";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { api, taiAnh } from "@/lib/api";
import type { BanNhap, ChatKetQua, NhapTrongTin, State, TinNhan } from "@/lib/types";
import { thuNhoAnh } from "@/lib/image";
import AnhS3 from "./AnhS3";
import Markdown from "./Markdown";
import NhapPanel from "./NhapPanel";
import TheHopDong from "./TheHopDong";
import TheQR from "./TheQR";
import { Card, cn } from "./ui";

type Tin = { role: "user" | "assistant"; text: string; anh?: string[]; hopDong?: string[]; /** ảnh trong lịch sử: khóa S3 */ anhS3?: string[]; ghiChu?: string; loi?: boolean; qr?: string[]; nhap?: NhapTrongTin[];
  /** Bản nháp đầy đủ máy chủ vừa trả về, và dữ liệu nhà trọ lúc đó: trước khi dữ liệu kịp tải lại, hiện bản nháp từ đây
   *  (không thì khung chat tưởng bản nháp đã xử lý / hợp đồng đã bị bỏ, trong khoảng 1 giây). */
  nhapDay?: BanNhap[]; stateLuc?: State };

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

// Lịch sử lưu kèm ghi chú đọc ảnh cho AI ("[Ảnh A1 — của phòng P2: loại=..., chỉ số đọc được=...]"): AI cần nó để nhớ,
// chủ trọ thì không. Khi hiện lại tin cũ, bỏ ghi chú và thay bằng một dòng ngắn.
function boGhiChuAnh(text: string): { text: string; soAnh: number } {
  let soAnh = 0;
  const sach = text.replace(/\n*\[Ảnh A\d+[^\]]*\]/g, () => {
    soAnh += 1;
    return "";
  });
  return { text: sach.trim(), soAnh };
}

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
      className="inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-xs text-muc-3 hover:bg-mat-2 hover:text-muc-2"
    >
      {ok ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
      {ok ? "Đã chép" : "Sao chép"}
    </button>
  );
}

/** Bản nháp của MỘT lượt trả lời: còn chờ thì duyệt / bỏ ngay tại đây (cùng bản nháp với trang Chờ duyệt, duyệt ở đâu
 *  cũng được); đã xử lý thì ghi một dòng. Duyệt lập hóa đơn xong, thẻ QR + link gửi người thuê hiện ngay dưới tin. */
function NhapTrongChat({
  tin,
  viTri,
  state,
  onXong,
  capNhat,
}: {
  tin: Tin;
  viTri: number;
  state: State;
  onXong: () => Promise<void>;
  capNhat: (viTri: number, sua: (t: Tin) => Tin) => void;
}) {
  const ds = tin.nhap || [];
  // Dữ liệu chưa tải lại kể từ lúc nhận tin: bản nháp "chờ" lấy từ câu trả lời của máy chủ
  const chuaTaiLai = !!tin.nhapDay && tin.stateLuc === state;
  const dangCho = chuaTaiLai
    ? tin.nhapDay!.filter((n) => ds.find((x) => x.id === n.id)?.trang_thai === "cho")
    : state.ban_nhap.filter((n) => ds.some((x) => x.id === n.id));
  const daXong = ds.filter((x) => !dangCho.some((n) => n.id === x.id));

  function daXuLy(id: string, viec: "duyet" | "huy", hoaDon: string[]) {
    // duyệt bản nối tiếp = duyệt luôn các bản nó cần; bỏ một bản = bỏ luôn các bản nối sau nó
    const lienQuan =
      viec === "duyet"
        ? [id, ...(state.ban_nhap.find((n) => n.id === id)?.phu_thuoc || [])]
        : [id, ...state.ban_nhap.filter((n) => n.phu_thuoc?.includes(id)).map((n) => n.id)];
    const trangThai: NhapTrongTin["trang_thai"] = viec === "duyet" ? "da_duyet" : "da_bo";
    capNhat(viTri, (t) => ({
      ...t,
      nhap: t.nhap?.map((x) => (lienQuan.includes(x.id) ? { ...x, trang_thai: trangThai } : x)),
      qr: hoaDon.length ? [...new Set([...(t.qr || []), ...hoaDon])] : t.qr,
    }));
  }

  return (
    <>
      {daXong.length > 0 && (
        <ul className="mt-2 space-y-1 text-sm text-muc-2">
          {daXong.map((x) => (
            <li key={x.id} className="flex items-start gap-1.5">
              {x.trang_thai === "da_bo" ? (
                <X className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              ) : (
                <Check className="mt-0.5 h-3.5 w-3.5 shrink-0 text-da-thu" aria-hidden="true" />
              )}
              <span>
                <b className="font-medium text-muc">{x.trang_thai === "da_bo" ? "Đã bỏ" : x.trang_thai === "da_duyet" ? "Đã duyệt" : "Đã xử lý"}</b>
                {": "}
                {x.mo_ta}
              </span>
            </li>
          ))}
        </ul>
      )}
      {dangCho.length > 0 && <NhapPanel nhaps={dangCho} onXong={onXong} gon onDaXuLy={daXuLy} />}
    </>
  );
}

export default function ChatPanel({
  state,
  onXong,
  soNhap,
  moDuyet,
  phienId,
  tinBanDau,
  onPhien,
  dauKhung,
}: {
  state: State;
  onXong: () => Promise<void>;
  soNhap: number;
  moDuyet: () => void;
  /** Cuộc trò chuyện đang mở; null = cuộc trò chuyện mới (máy chủ tạo khi gửi tin đầu tiên). */
  phienId: string | null;
  tinBanDau: TinNhan[];
  /** Gọi sau mỗi tin: mã cuộc trò chuyện (mới tạo hoặc đang mở) để trang cập nhật danh sách. */
  onPhien: (id: string) => void;
  /** Nút ở đầu khung chat (mở danh sách cuộc trò chuyện trên điện thoại, tạo cuộc trò chuyện mới). */
  dauKhung?: ReactNode;
}) {
  const [tins, setTins] = useState<Tin[]>(() =>
    tinBanDau.map((t) => {
      if (t.role !== "user") return { role: t.role, text: t.text, qr: t.qr, hopDong: t.hop_dong, nhap: t.nhap };
      const { text, soAnh } = boGhiChuAnh(t.text);
      // có khóa ảnh thì hiện ảnh thật; lịch sử cũ (trước khi lưu ảnh) thì ghi "(kèm N ảnh)"
      if (t.anh?.length) return { role: t.role, text, anhS3: t.anh };
      return { role: t.role, text: soAnh ? `${text}${text ? "\n" : ""}(kèm ${soAnh} ảnh)` : text };
    }),
  );
  const phien = useRef(phienId);
  const stateMoi = useRef(state); // dữ liệu nhà trọ mới nhất (để biết tin nào nhận trước lần tải lại)
  stateMoi.current = state;
  const [text, setText] = useState("");
  const [anh, setAnh] = useState<{ file: File; xem: string }[]>([]);
  const [dangGui, setDangGui] = useState(false);
  const [dangDocAnh, setDangDocAnh] = useState(false);
  const coAnhMau = state.nha_tro.kich_ban === "co_du_lieu" || state.nha_tro.kich_ban === "day_du";

  async function dungAnhMau(m: (typeof ANH_MAU)[number]) {
    const blob = await (await fetch(m.src)).blob();
    const file = new File([blob], m.src.split("/").pop()!, { type: "image/jpeg" });
    setAnh((a) => [...a, { file, xem: URL.createObjectURL(file) }].slice(0, 6));
    setText((t) => (t.trim() ? `${t}, ${m.text}` : m.text));
    oNhap.current?.focus();
  }
  const cuoi = useRef<HTMLDivElement>(null);
  const chonAnh = useRef<HTMLInputElement>(null);

  /** Thêm ảnh đính kèm từ nút chọn ảnh, dán (Ctrl+V) hoặc kéo thả; tối đa 6 ảnh một tin. */
  function themAnh(files: File[]) {
    const anhMoi = files.filter((f) => f.type.startsWith("image/"));
    if (!anhMoi.length) return;
    setAnh((a) => [...a, ...anhMoi.slice(0, Math.max(0, 6 - a.length)).map((file) => ({ file, xem: URL.createObjectURL(file) }))]);
    oNhap.current?.focus();
  }
  const oNhap = useRef<HTMLTextAreaElement>(null);

  /** Duyệt / bỏ ngay trong tin: ghi trạng thái từng bản nháp và thêm thẻ QR các hóa đơn vừa lập vào đúng tin đó. */
  function capNhatTin(viTri: number, sua: (t: Tin) => Tin) {
    setTins((ds) => ds.map((t, j) => (j === viTri ? sua(t) : t)));
  }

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
      const r = await api<ChatKetQua>("/api/chat", { body: { text: noiDung, anh: keys, phien: phien.current } });
      if (r.phien) {
        phien.current = r.phien;
        onPhien(r.phien);
      }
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
        .join("\n");
      setTins((t) => [...t, { role: "assistant", text: r.tra_loi, ghiChu: docAnh || undefined, nhap: r.ban_nhap.map((n) => ({ id: n.id, mo_ta: n.mo_ta, loai: n.loai, trang_thai: "cho" as const })), nhapDay: r.ban_nhap, stateLuc: stateMoi.current, qr: r.qr, hopDong: r.ban_nhap.filter((n) => n.loai === "hop_dong").map((n) => n.id) }]);
      await onXong();
    } catch (e) {
      setTins((t) => [...t, { role: "assistant", text: (e as Error).message, loi: true }]);
    } finally {
      setDangGui(false);
      setDangDocAnh(false);
    }
  }

  return (
    <Card className="flex h-[calc(100dvh-12.5rem)] flex-col overflow-hidden lg:h-[calc(100dvh-5rem)]">
      <div className="flex items-center gap-3 border-b border-vach px-4 py-3">
        <span className="text-muc" aria-hidden="true">
          <NotebookPen className="h-[18px] w-[18px]" />
        </span>
        <div className="min-w-0">
          <p className="font-semibold leading-tight">Trợ lý AI</p>
          <p className="truncate text-xs text-muc-3">Gửi ảnh đồng hồ kèm tên phòng, hoặc nhắn yêu cầu</p>
        </div>
        {dauKhung && <div className="ml-auto flex shrink-0 items-center gap-1">{dauKhung}</div>}
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto bg-mat/60 px-3 py-4 sm:px-4">
        {tins.length === 0 && (
          <div className="mx-auto max-w-xl pt-6 text-center">
            <p className="flex items-center justify-center gap-2 font-semibold">
              <Camera className="h-5 w-5 text-bien-700" /> Nhắn trợ lý như nhắn tin
            </p>
            <ol className="mt-3 space-y-2 text-left text-sm text-muc-2">
              {[
                <>Chụp công tơ, gửi ảnh kèm tên phòng: <b>“phòng 1”</b>. Nhiều ảnh: <b>“lần lượt phòng 1, 2, 3”</b>. Hoặc gõ <b>“điện phòng 1 là 1500”</b>.</>,
                <>Thay đổi trợ lý soạn nằm ở <b>Chờ duyệt</b>. Bạn bấm Duyệt mới có hiệu lực.</>,
                <>Nhắn <b>“lập hóa đơn tháng này”</b> rồi gửi link có mã QR cho người thuê.</>,
              ].map((c, i) => (
                <li key={i} className="flex gap-2.5 rounded-lg bg-giay px-2.5 py-2 ring-1 ring-muc/5">
                  <span className="grid h-5 w-5 shrink-0 place-items-center rounded-full bg-bien-700 text-[11px] font-bold text-tren-bien">{i + 1}</span>
                  <span>{c}</span>
                </li>
              ))}
            </ol>
            {coAnhMau && (
              <>
                <p className="mt-4 text-sm font-medium text-muc-2">Không có đồng hồ ở đây? Thử ảnh thật:</p>
                <div className="mt-2 flex flex-wrap justify-center gap-2">
                  {ANH_MAU.map((m) => (
                    <button
                      key={m.src}
                      onClick={() => dungAnhMau(m)}
                      className="flex items-center gap-2 rounded-xl bg-giay p-1.5 pr-3 text-sm font-medium ring-1 ring-muc/10 hover:ring-bien-600"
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
              <div className="max-w-[85%] rounded-lg rounded-br-sm bg-bien-700 px-3.5 py-2 text-[15px] text-tren-bien shadow-sm">
                {t.anh && t.anh.length > 0 && (
                  <div className="mb-2 flex flex-wrap gap-1.5">
                    {t.anh.map((src) => (
                      // eslint-disable-next-line @next/next/no-img-element
                      <img key={src} src={src} alt="" className="h-20 w-20 rounded-lg object-cover ring-1 ring-giay/30" />
                    ))}
                  </div>
                )}
                {t.anhS3 && t.anhS3.length > 0 && (
                  <div className={cn("flex flex-wrap gap-1.5", t.text && "mb-2")}>
                    {t.anhS3.map((k, j) => (
                      <AnhS3
                        key={k}
                        s3Key={k}
                        alt={`Ảnh ${j + 1} chủ trọ gửi`}
                        className="h-20 w-20 ring-1 ring-giay/30"
                        onClick={(url) => window.open(url, "_blank", "noopener")}
                      />
                    ))}
                  </div>
                )}
                {t.text && <span className="whitespace-pre-wrap wrap-anywhere">{t.text}</span>}
              </div>
            </div>
          ) : (
            <div key={i} className="flex gap-2">
              <span className="mt-1 shrink-0 text-muc-3" aria-hidden="true">
                <NotebookPen className="h-3.5 w-3.5" />
              </span>
              <div className="min-w-0 max-w-[88%]">
                <div
                  className={cn(
                    "rounded-lg rounded-tl-sm px-3.5 py-2.5 text-[15px] leading-relaxed ring-1",
                    t.loi ? "bg-dau-nen text-dau ring-dau" : "bg-giay ring-muc/5",
                  )}
                >
                  <Markdown text={t.text} />
                  {t.ghiChu && <p className="mt-2 whitespace-pre-line rounded-md bg-mat px-2 py-1 text-xs text-muc-2">{t.ghiChu}</p>}
                </div>
                {t.nhap?.length ? <NhapTrongChat tin={t} viTri={i} state={state} onXong={onXong} capNhat={capNhatTin} /> : null}
                {t.qr?.map((m) => <TheQR key={m} maHd={m} />)}
                {t.hopDong?.map((id) => (
                  <TheHopDong key={id} id={id} tam={t.stateLuc === state ? t.nhapDay?.find((n) => n.id === id) : undefined}
                    daDuyet={t.nhap?.find((x) => x.id === id)?.trang_thai === "da_duyet"} />
                ))}
                <div className="mt-1 flex items-center gap-1">{!t.loi && <NutSaoChep text={t.text} />}</div>
              </div>
            </div>
          ),
        )}

        {dangGui && (
          <div className="flex gap-2">
            <span className="mt-1 text-muc-3" aria-hidden="true">
              <NotebookPen className="h-3.5 w-3.5" />
            </span>
            <div className="flex items-center gap-2 rounded-lg rounded-tl-sm bg-giay px-4 py-3 ring-1 ring-muc/5">
              <span className="flex gap-1">
                {[0, 1, 2].map((d) => (
                  <span key={d} className="h-1.5 w-1.5 animate-pulse rounded-full bg-muc-3" style={{ animationDelay: `${d * 0.15}s` }} />
                ))}
              </span>
              {dangDocAnh && <span className="text-sm text-muc-3">Đang đọc ảnh đồng hồ hai lần để đối chiếu, mất khoảng 10 đến 20 giây</span>}
            </div>
          </div>
        )}
        <div ref={cuoi} />
      </div>

      <div className="border-t border-vach bg-giay p-3">
        {soNhap > 0 && (
          <button
            type="button"
            onClick={moDuyet}
            className="mb-2 flex w-full items-center justify-center gap-1.5 whitespace-nowrap rounded-[10px] bg-mat py-1.5 text-sm font-semibold text-muc ring-1 ring-inset ring-vach"
          >
            <ClipboardCheck className="h-4 w-4" /> {soNhap} bản nháp chờ duyệt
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
              className="whitespace-nowrap rounded-full bg-mat-2 px-3 py-1.5 text-xs font-medium text-muc-2 hover:bg-vach disabled:opacity-50"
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
                <img src={a.xem} alt="" className="h-16 w-16 rounded-xl object-cover ring-1 ring-muc/10" />
                <button
                  title="Bỏ ảnh"
                  className="absolute -right-1.5 -top-1.5 grid h-5 w-5 place-items-center rounded-full bg-muc text-tren-bien"
                  onClick={() => setAnh(anh.filter((x) => x !== a))}
                >
                  <X className="h-3 w-3" />
                </button>
              </div>
            ))}
          </div>
        )}
        <form
          className="flex items-end gap-2 rounded-2xl bg-mat p-1.5 ring-1 ring-vach focus-within:ring-2 focus-within:ring-bien-600"
          onSubmit={(e) => {
            e.preventDefault();
            gui();
          }}
          // kéo thả ảnh từ máy vào ô nhập
          onDragOver={(e) => {
            if (e.dataTransfer.types.includes("Files")) e.preventDefault();
          }}
          onDrop={(e) => {
            if (!e.dataTransfer.files.length) return;
            e.preventDefault();
            themAnh(Array.from(e.dataTransfer.files));
          }}
        >
          <input
            ref={chonAnh}
            type="file"
            accept="image/*"
            multiple
            hidden
            onChange={(e) => {
              themAnh(Array.from(e.target.files || []));
              e.target.value = "";
            }}
          />
          <button
            type="button"
            title="Đính kèm ảnh đồng hồ / biên lai"
            onClick={() => chonAnh.current?.click()}
            className="grid h-10 w-10 shrink-0 place-items-center rounded-xl text-muc-3 hover:bg-giay hover:text-bien-700"
          >
            <ImagePlus className="h-5 w-5" />
          </button>
          <textarea
            ref={oNhap}
            value={text}
            onChange={(e) => setText(e.target.value)}
            onPaste={(e) => {
              // Dán ảnh (Ctrl+V ảnh chụp màn hình, ảnh chép từ Zalo...): thêm vào ảnh đính kèm. Chỉ chặn dán mặc định
              // khi bộ nhớ tạm không có chữ, để dán chữ vẫn bình thường.
              const files = Array.from(e.clipboardData.files).filter((f) => f.type.startsWith("image/"));
              if (!files.length) return;
              if (!e.clipboardData.getData("text/plain")) e.preventDefault();
              themAnh(files);
            }}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                gui();
              }
            }}
            rows={1}
            placeholder={anh.length ? "Ảnh của phòng nào? vd: lần lượt phòng 1, 2" : "Nhắn cho trợ lý, hoặc dán ảnh công tơ (Ctrl+V)…"}
            className="max-h-32 min-h-10 flex-1 resize-none bg-transparent px-1 py-2 text-[15px] outline-none placeholder:text-muc-3"
          />
          <button
            disabled={dangGui || (!text.trim() && anh.length === 0)}
            title="Gửi"
            className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-bien-700 text-tren-bien shadow-sm hover:bg-bien-800 disabled:bg-vach-dam"
          >
            {dangGui ? <LoaderCircle className="h-5 w-5 animate-spin" /> : <Send className="h-4.5 w-4.5" />}
          </button>
        </form>
      </div>
    </Card>
  );
}

"use client";

import { ClipboardCheck, DoorOpen, LogOut, MessageSquare, Receipt, Wallet } from "lucide-react";
import { useRouter } from "next/navigation";
import { use, useCallback, useEffect, useMemo, useState } from "react";
import { browser } from "react-dom";
import { ApiLoi, api, token } from "@/lib/api";
import { tenKy, vnd } from "@/lib/format";
import type { State } from "@/lib/types";
import ChatPanel from "./ChatPanel";
import NhapPanel from "./NhapPanel";
import { HoaDonTab } from "./tabs/HoaDonTab";
import { PhongTab } from "./tabs/PhongTab";
import { TienVeTab } from "./tabs/TienVeTab";
import { Badge, Card, Logo, Stat, cn } from "./ui";

type Muc = "tro-ly" | "duyet" | "hoa-don" | "tien-ve" | "phong";

const MUC: { id: Muc; ten: string; icon: typeof MessageSquare }[] = [
  { id: "tro-ly", ten: "Trợ lý", icon: MessageSquare },
  { id: "duyet", ten: "Duyệt", icon: ClipboardCheck },
  { id: "hoa-don", ten: "Hóa đơn", icon: Receipt },
  { id: "tien-ve", ten: "Tiền về", icon: Wallet },
  { id: "phong", ten: "Phòng", icon: DoorOpen },
];
const TAB_MAY_TINH: Muc[] = ["hoa-don", "tien-ve", "phong"];

export default function Dashboard() {
  use(browser("Phiên đăng nhập lưu trong localStorage."));
  const router = useRouter();
  const [state, setState] = useState<State | null>(null);
  const [loi, setLoi] = useState("");
  const [muc, setMuc] = useState<Muc>("tro-ly"); // điện thoại: màn đang mở
  const [tab, setTab] = useState<Muc>("hoa-don"); // máy tính: tab bên phải

  const xuLyLoi = useCallback(
    (e: unknown) => {
      if (e instanceof ApiLoi && e.status === 401) {
        token.xoa();
        router.replace("/");
        return;
      }
      setLoi((e as Error).message);
    },
    [router],
  );

  const taiLai = useCallback(
    () =>
      api<State>("/api/state")
        .then((s) => {
          setState(s);
          setLoi("");
        })
        .catch(xuLyLoi),
    [xuLyLoi],
  );

  useEffect(() => {
    if (!token.get()) {
      router.replace("/");
      return;
    }
    let huy = false;
    api<State>("/api/state")
      .then((s) => !huy && setState(s))
      .catch((e) => !huy && xuLyLoi(e));
    return () => {
      huy = true;
    };
  }, [router, xuLyLoi]);

  const so = useMemo(() => {
    if (!state) return null;
    const kyMoi = [...new Set(state.hoa_don.map((h) => h.ky))].sort().at(-1);
    const hdKy = state.hoa_don.filter((h) => h.ky === kyMoi);
    const conNo = state.hoa_don.reduce((s, h) => s + Math.max(0, h.tong - h.da_thu), 0);
    const phongNo = new Set(state.hoa_don.filter((h) => h.tong > h.da_thu).map((h) => h.phong)).size;
    return {
      kyMoi,
      phaiThu: hdKy.reduce((s, h) => s + h.tong, 0),
      daThu: hdKy.reduce((s, h) => s + h.da_thu, 0),
      conNo,
      phongNo,
      daChot: state.phong.filter((p) => p.chi_so.dien != null).length,
    };
  }, [state]);

  if (!state || !so) {
    return (
      <div className="grid flex-1 place-items-center p-10 text-stone-500">
        <div className="flex items-center gap-3">
          <span className="h-5 w-5 animate-spin rounded-full border-2 border-teal-600 border-t-transparent" />
          {loi || "Đang tải nhà trọ…"}
        </div>
      </div>
    );
  }

  const soNhap = state.ban_nhap.length;
  const noiDung = (m: Muc) => {
    if (m === "hoa-don") return <HoaDonTab state={state} onXong={taiLai} />;
    if (m === "tien-ve") return <TienVeTab state={state} onXong={taiLai} />;
    if (m === "phong") return <PhongTab state={state} />;
    return null;
  };

  return (
    <div className="flex min-h-dvh flex-1 flex-col">
      <header className="sticky top-0 z-30 border-b border-stone-200/80 bg-white/85 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center gap-3 px-4 py-2.5">
          <span className="hidden sm:block">
            <Logo />
          </span>
          <span className="hidden h-6 w-px bg-stone-200 sm:block" />
          <div className="min-w-0 flex-1">
            <p className="truncate font-semibold leading-tight">{state.nha_tro.ten}</p>
            <p className="flex items-center gap-1.5 text-xs text-stone-500">
              Kỳ {tenKy(state.ky_hien_tai).toLowerCase()}
              {state.nha_tro.thu_nghiem && (
                <Badge tone="amber" className="py-0 text-[10px]">
                  THỬ NGHIỆM · dữ liệu giả
                </Badge>
              )}
            </p>
          </div>
          <button
            title="Thoát"
            className="grid h-9 w-9 place-items-center rounded-xl text-stone-500 hover:bg-stone-100 hover:text-stone-900"
            onClick={() => {
              token.xoa();
              router.replace("/");
            }}
          >
            <LogOut className="h-4.5 w-4.5" />
          </button>
        </div>
      </header>

      {loi && <p className="mx-auto mt-3 w-full max-w-7xl px-4 text-sm text-red-600">{loi}</p>}

      <div className="mx-auto grid w-full max-w-7xl flex-1 grid-cols-1 gap-5 px-3 pb-24 pt-3 sm:px-4 lg:grid-cols-[minmax(0,420px)_minmax(0,1fr)] lg:pb-6 lg:pt-5">
        {/* Cột trái: trợ lý (máy tính luôn hiện; điện thoại hiện khi chọn "Trợ lý") */}
        <div className={cn("min-w-0", muc === "tro-ly" ? "block" : "hidden lg:block")}>
          <ChatPanel state={state} onXong={taiLai} soNhap={soNhap} moDuyet={() => setMuc("duyet")} />
        </div>

        {/* Cột phải */}
        <div className="min-w-0 space-y-4">
          <div className="hidden grid-cols-2 gap-3 lg:grid xl:grid-cols-4">
            <Stat
              icon={<Wallet className="h-4 w-4" />}
              label="Còn phải thu"
              value={vnd(so.conNo)}
              hint={so.phongNo ? `${so.phongNo} phòng còn nợ` : "Không ai nợ"}
              tone={so.conNo ? "warn" : "good"}
            />
            <Stat
              icon={<Receipt className="h-4 w-4" />}
              label={so.kyMoi ? `Đã thu ${tenKy(so.kyMoi).toLowerCase()}` : "Đã thu"}
              value={vnd(so.daThu)}
              hint={so.phaiThu ? `trên ${vnd(so.phaiThu)}` : undefined}
              tone="good"
            />
            <Stat
              icon={<ClipboardCheck className="h-4 w-4" />}
              label="Chờ bạn duyệt"
              value={String(soNhap)}
              hint={soNhap ? "bản nháp do AI tạo" : "Không có gì cần duyệt"}
              tone={soNhap ? "warn" : "default"}
            />
            <Stat
              icon={<DoorOpen className="h-4 w-4" />}
              label="Chỉ số kỳ này"
              value={`${so.daChot}/${state.phong.length}`}
              hint="phòng đã chốt điện"
            />
          </div>

          <div className={cn(muc === "duyet" ? "block" : "hidden lg:block")}>
            <NhapPanel nhaps={state.ban_nhap} onXong={taiLai} />
          </div>

          {/* Máy tính: các tab */}
          <Card className="hidden lg:block">
            <nav className="flex gap-1 border-b border-stone-100 p-2">
              {TAB_MAY_TINH.map((id) => {
                const m = MUC.find((x) => x.id === id)!;
                return (
                  <button
                    key={id}
                    onClick={() => setTab(id)}
                    className={cn(
                      "inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium",
                      tab === id ? "bg-stone-900 text-white" : "text-stone-600 hover:bg-stone-100",
                    )}
                  >
                    <m.icon className="h-4 w-4" />
                    {m.ten}
                  </button>
                );
              })}
            </nav>
            <div className="p-3">{noiDung(tab)}</div>
          </Card>

          {/* Điện thoại: một màn mỗi lần */}
          {(muc === "hoa-don" || muc === "tien-ve" || muc === "phong") && (
            <Card className="p-3 lg:hidden">{noiDung(muc)}</Card>
          )}
          {muc === "duyet" && soNhap === 0 && (
            <Card className="p-6 text-center text-sm text-stone-500 lg:hidden">Không có bản nháp nào cần duyệt.</Card>
          )}
        </div>
      </div>

      {/* Thanh điều hướng dưới đáy (điện thoại) */}
      <nav className="fixed inset-x-0 bottom-0 z-30 border-t border-stone-200 bg-white/95 pb-[env(safe-area-inset-bottom)] backdrop-blur lg:hidden">
        <div className="mx-auto grid max-w-md grid-cols-5">
          {MUC.map((m) => (
            <button
              key={m.id}
              onClick={() => setMuc(m.id)}
              className={cn("relative flex flex-col items-center gap-0.5 py-2 text-[11px] font-medium", muc === m.id ? "text-teal-700" : "text-stone-500")}
            >
              <m.icon className="h-5 w-5" />
              {m.ten}
              {m.id === "duyet" && soNhap > 0 && (
                <span className="absolute right-[22%] top-1 grid h-4 min-w-4 place-items-center rounded-full bg-amber-500 px-1 text-[10px] font-bold text-white">
                  {soNhap}
                </span>
              )}
            </button>
          ))}
        </div>
      </nav>
    </div>
  );
}

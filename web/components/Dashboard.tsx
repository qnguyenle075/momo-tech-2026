"use client";

import { useRouter } from "next/navigation";
import { use, useCallback, useEffect, useState } from "react";
import { browser } from "react-dom";
import { ApiLoi, api, token, type State } from "@/lib/api";
import ChatPanel from "./ChatPanel";
import NhapPanel from "./NhapPanel";
import { BienLaiTab, HoaDonTab, PhongTab, TienVeTab } from "./Tabs";

const TABS = [
  { id: "hoa-don", ten: "Hóa đơn" },
  { id: "phong", ten: "Phòng" },
  { id: "tien-ve", ten: "Tiền về" },
  { id: "bien-lai", ten: "Biên lai" },
] as const;

export default function Dashboard() {
  use(browser("Phiên đăng nhập lưu trong localStorage."));
  const router = useRouter();
  const [state, setState] = useState<State | null>(null);
  const [loi, setLoi] = useState("");
  const [tab, setTab] = useState<(typeof TABS)[number]["id"]>("hoa-don");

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

  if (!state) {
    return <div className="p-10 text-center text-stone-500">{loi || "Đang tải nhà trọ…"}</div>;
  }

  return (
    <div className="flex-1 flex flex-col">
      <header className="sticky top-0 z-20 border-b border-stone-200 bg-white/90 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3">
          <div>
            <p className="font-semibold">{state.nha_tro.ten}</p>
            <p className="text-xs text-stone-500">
              Kỳ hiện tại: tháng {Number(state.ky_hien_tai.slice(5))}/{state.ky_hien_tai.slice(0, 4)}
              {state.nha_tro.demo && <span className="ml-2 rounded bg-amber-100 px-1.5 py-0.5 text-amber-800">DEMO · dữ liệu giả</span>}
            </p>
          </div>
          <button
            className="text-sm text-stone-500 hover:text-stone-900"
            onClick={() => {
              token.xoa();
              router.replace("/");
            }}
          >
            Thoát
          </button>
        </div>
      </header>

      {loi && <p className="mx-auto mt-3 max-w-7xl px-4 text-sm text-red-600">{loi}</p>}

      <div className="mx-auto grid w-full max-w-7xl flex-1 gap-4 px-4 py-4 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
        <ChatPanel state={state} onXong={taiLai} />

        <div className="space-y-4 min-w-0">
          <NhapPanel nhaps={state.ban_nhap} onXong={taiLai} />

          <div className="rounded-2xl border border-stone-200 bg-white">
            <nav className="flex gap-1 overflow-x-auto border-b border-stone-200 p-2">
              {TABS.map((t) => (
                <button
                  key={t.id}
                  onClick={() => setTab(t.id)}
                  className={`whitespace-nowrap rounded-lg px-3 py-1.5 text-sm font-medium ${
                    tab === t.id ? "bg-teal-700 text-white" : "text-stone-600 hover:bg-stone-100"
                  }`}
                >
                  {t.ten}
                </button>
              ))}
            </nav>
            <div className="p-3">
              {tab === "hoa-don" && <HoaDonTab state={state} onXong={taiLai} />}
              {tab === "phong" && <PhongTab state={state} />}
              {tab === "tien-ve" && <TienVeTab state={state} onXong={taiLai} />}
              {tab === "bien-lai" && <BienLaiTab state={state} />}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

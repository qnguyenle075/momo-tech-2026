"use client";

import { ArrowRight, LoaderCircle } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { api, token } from "@/lib/api";
import { Button, cn } from "./ui";

export default function BatDau() {
  const router = useRouter();
  const [dangTai, setDangTai] = useState(false);
  const [loi, setLoi] = useState("");
  const [moForm, setMoForm] = useState<"" | "dang-nhap" | "dang-ky">("");
  const [tenDn, setTenDn] = useState("");
  const [mk, setMk] = useState("");
  const [tenNha, setTenNha] = useState("");

  async function chay(fn: () => Promise<{ token: string }>) {
    setDangTai(true);
    setLoi("");
    try {
      const r = await fn();
      token.set(r.token);
      router.push("/app");
    } catch (e) {
      setLoi((e as Error).message);
      setDangTai(false);
    }
  }

  const input = "w-full rounded-xl border-0 bg-white px-3.5 py-2.5 ring-1 ring-inset ring-stone-300 placeholder:text-stone-400 focus:ring-2 focus:ring-teal-600 outline-none";

  return (
    <div className="max-w-md">
      <Button size="lg" className="w-full sm:w-auto" disabled={dangTai} onClick={() => chay(() => api("/api/demo/start", { body: {}, auth: false }))}>
        {dangTai ? <LoaderCircle className="h-5 w-5 animate-spin" /> : null}
        {dangTai ? "Đang tạo nhà trọ demo…" : "Dùng thử ngay"}
        {!dangTai && <ArrowRight className="h-5 w-5" />}
      </Button>
      <p className="mt-3 text-sm text-stone-500">Không cần đăng ký · Tạo sẵn nhà trọ demo 6 phòng với dữ liệu giả, riêng cho bạn.</p>

      <div className="mt-5 flex gap-1 text-sm">
        {(["dang-nhap", "dang-ky"] as const).map((f) => (
          <button
            key={f}
            onClick={() => setMoForm(moForm === f ? "" : f)}
            className={cn("rounded-lg px-3 py-1.5 font-medium", moForm === f ? "bg-stone-900 text-white" : "text-stone-600 hover:bg-white")}
          >
            {f === "dang-nhap" ? "Đăng nhập" : "Tạo nhà trọ của tôi"}
          </button>
        ))}
      </div>

      {moForm && (
        <form
          className="mt-3 space-y-2.5 rounded-2xl bg-white/80 p-4 shadow-sm ring-1 ring-stone-900/5"
          onSubmit={(e) => {
            e.preventDefault();
            chay(() =>
              api(moForm === "dang-ky" ? "/api/dang-ky" : "/api/dang-nhap", {
                body: { ten_dang_nhap: tenDn, mat_khau: mk, ten_nha_tro: tenNha },
                auth: false,
              }),
            );
          }}
        >
          {moForm === "dang-ky" && <input className={input} placeholder="Tên nhà trọ" value={tenNha} onChange={(e) => setTenNha(e.target.value)} />}
          <input className={input} placeholder="Tên đăng nhập" autoComplete="username" value={tenDn} onChange={(e) => setTenDn(e.target.value)} />
          <input
            className={input}
            placeholder="Mật khẩu (ít nhất 8 ký tự)"
            type="password"
            autoComplete={moForm === "dang-ky" ? "new-password" : "current-password"}
            value={mk}
            onChange={(e) => setMk(e.target.value)}
          />
          <Button variant="dark" className="w-full" disabled={dangTai}>
            {moForm === "dang-ky" ? "Tạo tài khoản" : "Đăng nhập"}
          </Button>
        </form>
      )}
      {loi && <p className="mt-3 text-sm text-red-600">{loi}</p>}
    </div>
  );
}

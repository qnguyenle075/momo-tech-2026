"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { api, token } from "@/lib/api";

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

  return (
    <div className="max-w-md">
      <button
        onClick={() => chay(() => api("/api/demo/start", { body: {}, auth: false }))}
        disabled={dangTai}
        className="w-full rounded-xl bg-teal-700 px-6 py-4 text-lg font-semibold text-white shadow-sm hover:bg-teal-800 disabled:opacity-60"
      >
        {dangTai ? "Đang tạo nhà trọ demo…" : "Dùng thử ngay — không cần đăng ký"}
      </button>
      <p className="mt-2 text-sm text-stone-500">
        Tạo một nhà trọ demo 6 phòng với dữ liệu giả, riêng cho bạn.
      </p>

      <div className="mt-5 flex gap-4 text-sm">
        <button className="text-teal-700 underline" onClick={() => setMoForm(moForm === "dang-nhap" ? "" : "dang-nhap")}>
          Đăng nhập
        </button>
        <button className="text-teal-700 underline" onClick={() => setMoForm(moForm === "dang-ky" ? "" : "dang-ky")}>
          Tạo nhà trọ của tôi
        </button>
      </div>

      {moForm && (
        <form
          className="mt-3 space-y-2 rounded-xl border border-stone-200 bg-white p-4"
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
          {moForm === "dang-ky" && (
            <input className="w-full rounded-lg border px-3 py-2" placeholder="Tên nhà trọ" value={tenNha} onChange={(e) => setTenNha(e.target.value)} />
          )}
          <input className="w-full rounded-lg border px-3 py-2" placeholder="Tên đăng nhập" autoComplete="username" value={tenDn} onChange={(e) => setTenDn(e.target.value)} />
          <input className="w-full rounded-lg border px-3 py-2" placeholder="Mật khẩu (ít nhất 8 ký tự)" type="password" autoComplete={moForm === "dang-ky" ? "new-password" : "current-password"} value={mk} onChange={(e) => setMk(e.target.value)} />
          <button disabled={dangTai} className="w-full rounded-lg bg-stone-900 py-2 font-medium text-white disabled:opacity-60">
            {moForm === "dang-ky" ? "Tạo tài khoản" : "Đăng nhập"}
          </button>
        </form>
      )}
      {loi && <p className="mt-3 text-sm text-red-600">{loi}</p>}
    </div>
  );
}

"use client";

import { LoaderCircle } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { api, token } from "@/lib/api";
import { Button, cn } from "./ui";

export default function BatDau() {
  const router = useRouter();
  const [dangTai, setDangTai] = useState(false);
  const [loi, setLoi] = useState("");
  const [moForm, setMoForm] = useState<"dang-nhap" | "dang-ky">("dang-nhap");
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

  const input = "w-full rounded-xl border-0 bg-giay px-3.5 py-2.5 ring-1 ring-inset ring-vach-dam placeholder:text-muc-3 focus:ring-2 focus:ring-bien-600 outline-none";

  return (
    <div className="max-w-md">
      <div className="flex gap-1 text-sm">
        {(["dang-nhap", "dang-ky"] as const).map((f) => (
          <button
            key={f}
            onClick={() => setMoForm(f)}
            className={cn("rounded-lg px-3 py-1.5 font-medium", moForm === f ? "bg-muc text-tren-bien" : "text-muc-2 hover:bg-giay")}
          >
            {f === "dang-nhap" ? "Đăng nhập" : "Đăng ký"}
          </button>
        ))}
      </div>

      <form
        className="mt-3 space-y-2.5 rounded-2xl bg-giay/80 p-4 shadow-sm ring-1 ring-muc/5"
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
        <Button type="submit" variant="dark" className="w-full" disabled={dangTai}>
          {dangTai && <LoaderCircle className="h-4 w-4 animate-spin" />}
          {moForm === "dang-ky" ? "Đăng ký" : "Đăng nhập"}
        </Button>
      </form>
      {loi && <p className="mt-3 text-sm text-dau">{loi}</p>}
    </div>
  );
}

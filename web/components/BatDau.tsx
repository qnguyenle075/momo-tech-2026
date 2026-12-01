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

  // Coral: ô nhập cao 48px, bo 6px, viền mực mờ 1px không đổi bề dày; focus là viền ngoài (base.css), không đổi viền
  const input = "min-h-12 w-full rounded-[6px] border border-vach-dam bg-cotton px-3.5 text-base text-in placeholder:text-muc-3";

  return (
    <div className="max-w-md">
      {/* rãnh ép vào giấy, thẻ cotton chạy tới lựa chọn */}
      <div className="ranh inline-flex gap-1 p-1 text-sm">
        {(["dang-nhap", "dang-ky"] as const).map((f) => (
          <button
            key={f}
            type="button"
            onClick={() => setMoForm(f)}
            className={cn("rounded-[8px] px-3.5 py-1.5 font-medium", moForm === f ? "nut-cotton text-in" : "text-muc-2 transition-colors duration-[120ms] hover:text-muc")}
          >
            {f === "dang-nhap" ? "Đăng nhập" : "Đăng ký"}
          </button>
        ))}
      </div>

      <form
        className="giay-cotton mt-4 space-y-3 p-5"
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
        {moForm === "dang-ky" && <input className={input} aria-label="Tên nhà trọ" placeholder="Tên nhà trọ" value={tenNha} onChange={(e) => setTenNha(e.target.value)} />}
        <input className={input} aria-label="Tên đăng nhập" placeholder="Tên đăng nhập" autoComplete="username" value={tenDn} onChange={(e) => setTenDn(e.target.value)} />
        <input
          className={input}
          aria-label="Mật khẩu"
          placeholder="Mật khẩu (ít nhất 8 ký tự)"
          type="password"
          autoComplete={moForm === "dang-ky" ? "new-password" : "current-password"}
          value={mk}
          onChange={(e) => setMk(e.target.value)}
        />
        <Button type="submit" variant="dark" size="lg" className="w-full" disabled={dangTai}>
          {dangTai && <LoaderCircle className="h-4 w-4 animate-spin" />}
          {moForm === "dang-ky" ? "Đăng ký" : "Đăng nhập"}
        </Button>
      </form>
      {loi && <p className="mt-3 text-sm text-dau">{loi}</p>}
    </div>
  );
}

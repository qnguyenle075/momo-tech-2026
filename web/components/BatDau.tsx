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
  const [mk2, setMk2] = useState("");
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
  const input = "min-h-14 w-full rounded-[8px] border border-vach-dam bg-cotton px-4 text-lg text-in placeholder:text-muc-3";

  return (
    <div className="w-full">
      {/* rãnh ép vào giấy, thẻ cotton chạy tới lựa chọn */}
      <div className="ranh inline-flex gap-1 p-1 text-base">
        {(["dang-nhap", "dang-ky"] as const).map((f) => (
          <button
            key={f}
            type="button"
            onClick={() => {
              setMoForm(f);
              setLoi("");
            }}
            className={cn("rounded-[8px] px-5 py-2 font-medium", moForm === f ? "nut-cotton text-in" : "text-muc-2 transition-colors duration-[120ms] hover:text-muc")}
          >
            {f === "dang-nhap" ? "Đăng nhập" : "Đăng ký"}
          </button>
        ))}
      </div>

      <form
        className="giay-cotton mt-5 space-y-4 p-6 sm:p-8"
        onSubmit={(e) => {
          e.preventDefault();
          // Đăng ký: mật khẩu nhập 2 lần phải khớp (kiểm tra ở máy trước khi gửi)
          if (moForm === "dang-ky" && mk !== mk2) {
            setLoi("Hai lần nhập mật khẩu không khớp. Nhập lại giúp mình nhé.");
            return;
          }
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
        {moForm === "dang-ky" && (
          <input
            className={cn(input, mk2 && mk2 !== mk && "!border-dau")}
            aria-label="Nhập lại mật khẩu"
            aria-invalid={!!mk2 && mk2 !== mk}
            placeholder="Nhập lại mật khẩu"
            type="password"
            autoComplete="new-password"
            value={mk2}
            onChange={(e) => setMk2(e.target.value)}
          />
        )}
        {moForm === "dang-ky" && mk2 && mk2 !== mk && <p className="text-sm text-dau">Chưa khớp với mật khẩu ở trên.</p>}
        <Button type="submit" variant="dark" size="lg" className="w-full" disabled={dangTai}>
          {dangTai && <LoaderCircle className="h-4 w-4 animate-spin" />}
          {moForm === "dang-ky" ? "Đăng ký" : "Đăng nhập"}
        </Button>
      </form>
      {loi && <p className="mt-3 text-base text-dau" role="alert">{loi}</p>}
    </div>
  );
}

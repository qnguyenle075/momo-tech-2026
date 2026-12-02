"use client";

// Đăng nhập / Đăng ký / Quên mật khẩu.
// Đăng ký xong (hoặc đặt lại mật khẩu xong) hiện MÃ KHÔI PHỤC một lần trước khi vào sổ: quên mật khẩu thì dùng mã này
// để đặt mật khẩu mới ngay, không cần email hay chờ ai duyệt.

import { LoaderCircle } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { api, token } from "@/lib/api";
import MaKhoiPhuc from "./MaKhoiPhuc";
import OMatKhau from "./OMatKhau";
import { Button, cn } from "./ui";

type Form = "dang-nhap" | "dang-ky" | "quen";

export default function BatDau() {
  const router = useRouter();
  const [dangTai, setDangTai] = useState(false);
  const [loi, setLoi] = useState("");
  const [moForm, setMoForm] = useState<Form>("dang-nhap");
  const [tenDn, setTenDn] = useState("");
  const [mk, setMk] = useState("");
  const [mk2, setMk2] = useState("");
  const [tenNha, setTenNha] = useState("");
  const [maNhap, setMaNhap] = useState("");
  const [maMoi, setMaMoi] = useState(""); // mã khôi phục vừa cấp: hiện một lần rồi mới vào sổ

  function chonForm(f: Form) {
    setMoForm(f);
    setLoi("");
    setMk("");
    setMk2("");
  }

  async function chay(fn: () => Promise<{ token: string; ma_khoi_phuc?: string }>) {
    setDangTai(true);
    setLoi("");
    try {
      const r = await fn();
      token.set(r.token);
      if (r.ma_khoi_phuc) {
        setMaMoi(r.ma_khoi_phuc);
        setDangTai(false);
      } else router.push("/app");
    } catch (e) {
      setLoi((e as Error).message);
      setDangTai(false);
    }
  }

  // Coral: ô nhập cao 48px, bo 6px, viền mực mờ 1px không đổi bề dày; focus là viền ngoài (base.css), không đổi viền
  const input = "min-h-14 w-full rounded-[8px] border border-vach-dam bg-cotton px-4 text-lg text-in placeholder:text-muc-3";
  const canNhapLai = moForm !== "dang-nhap";

  if (maMoi)
    return (
      <div className="giay-cotton p-6 sm:p-8">
        <MaKhoiPhuc ma={maMoi} tenDn={tenDn} onXong={() => router.push("/app")} />
      </div>
    );

  return (
    <div className="w-full">
      {/* rãnh ép vào giấy, thẻ cotton chạy tới lựa chọn */}
      <div className="ranh inline-flex gap-1 p-1 text-base">
        {(["dang-nhap", "dang-ky"] as const).map((f) => (
          <button
            key={f}
            type="button"
            onClick={() => chonForm(f)}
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
          // mật khẩu (mới) nhập 2 lần phải khớp, kiểm ở máy trước khi gửi
          if (canNhapLai && mk !== mk2) {
            setLoi("Hai lần nhập mật khẩu không khớp. Nhập lại giúp mình nhé.");
            return;
          }
          if (moForm === "quen")
            chay(() => api("/api/quen-mat-khau", { body: { ten_dang_nhap: tenDn, ma_khoi_phuc: maNhap, mat_khau_moi: mk }, auth: false }));
          else
            chay(() =>
              api(moForm === "dang-ky" ? "/api/dang-ky" : "/api/dang-nhap", {
                body: { ten_dang_nhap: tenDn, mat_khau: mk, ten_nha_tro: tenNha },
                auth: false,
              }),
            );
        }}
      >
        {moForm === "quen" && (
          <div>
            <p className="text-lg font-semibold">Đặt lại mật khẩu</p>
            <p className="text-[15px] text-muc-2">Nhập mã khôi phục nhận được lúc đăng ký (hoặc tạo ở Cài đặt).</p>
          </div>
        )}
        {moForm === "dang-ky" && <input className={input} aria-label="Tên nhà trọ" placeholder="Tên nhà trọ" value={tenNha} onChange={(e) => setTenNha(e.target.value)} />}
        <input className={input} aria-label="Tên đăng nhập" placeholder="Tên đăng nhập" autoComplete="username" autoCapitalize="none" value={tenDn} onChange={(e) => setTenDn(e.target.value)} />
        {moForm === "quen" && (
          <input
            className={cn(input, "font-mono uppercase tracking-wider")}
            aria-label="Mã khôi phục"
            placeholder="Mã khôi phục (XXXX-XXXX-XXXX)"
            autoComplete="one-time-code"
            autoCapitalize="characters"
            spellCheck={false}
            value={maNhap}
            onChange={(e) => setMaNhap(e.target.value)}
          />
        )}
        <OMatKhau
          className={input}
          value={mk}
          onChange={setMk}
          placeholder={moForm === "quen" ? "Mật khẩu mới (ít nhất 8 ký tự)" : "Mật khẩu (ít nhất 8 ký tự)"}
          autoComplete={moForm === "dang-nhap" ? "current-password" : "new-password"}
        />
        {canNhapLai && (
          <OMatKhau className={input} value={mk2} onChange={setMk2} placeholder={moForm === "quen" ? "Nhập lại mật khẩu mới" : "Nhập lại mật khẩu"}
            autoComplete="new-password" loi={!!mk2 && mk2 !== mk} />
        )}
        {canNhapLai && mk2 && mk2 !== mk && <p className="text-sm text-dau">Chưa khớp với mật khẩu ở trên.</p>}
        <Button type="submit" variant="dark" size="lg" className="w-full" disabled={dangTai}>
          {dangTai && <LoaderCircle className="h-4 w-4 animate-spin" />}
          {moForm === "dang-ky" ? "Đăng ký" : moForm === "quen" ? "Đặt mật khẩu mới" : "Đăng nhập"}
        </Button>
        {moForm !== "dang-ky" && (
          <button
            type="button"
            onClick={() => chonForm(moForm === "quen" ? "dang-nhap" : "quen")}
            className="block w-full text-center text-[15px] font-medium text-muc-2 underline underline-offset-4 hover:text-muc"
          >
            {moForm === "quen" ? "Quay lại đăng nhập" : "Quên mật khẩu?"}
          </button>
        )}
      </form>
      {loi && <p className="mt-3 text-base text-dau" role="alert">{loi}</p>}
    </div>
  );
}

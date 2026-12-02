"use client";

// Mã khôi phục hiện MỘT lần (sau khi đăng ký, sau khi đặt lại mật khẩu, hoặc tạo mới ở Cài đặt).
// Quên mật khẩu thì nhập mã này để đặt mật khẩu mới ngay, không cần email hay chờ ai.

import { Check, Copy, Download, KeyRound } from "lucide-react";
import { useState } from "react";
import { Button } from "./ui";

export default function MaKhoiPhuc({ ma, tenDn, onXong, nhanNut = "Vào sổ nhà trọ" }: {
  ma: string;
  tenDn?: string;
  onXong?: () => void;
  nhanNut?: string;
}) {
  const [daChep, setDaChep] = useState(false);
  const [daLuu, setDaLuu] = useState(false);

  function taiVe() {
    const noiDung = `Trọ Nhàn - mã khôi phục mật khẩu\nTên đăng nhập: ${tenDn || ""}\nMã khôi phục: ${ma}\n\nQuên mật khẩu: trang Đăng nhập > Quên mật khẩu, nhập tên đăng nhập và mã này.\nMỗi mã dùng được một lần.\n`;
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([noiDung], { type: "text/plain;charset=utf-8" }));
    a.download = "tro-nhan-ma-khoi-phuc.txt";
    a.click();
    URL.revokeObjectURL(a.href);
    setDaLuu(true);
  }

  return (
    <div className="space-y-4">
      <div className="flex items-start gap-3">
        <KeyRound className="mt-1 h-5 w-5 shrink-0" aria-hidden="true" />
        <div>
          <p className="text-lg font-semibold">Lưu mã khôi phục</p>
          <p className="text-[15px] text-muc-2">
            Quên mật khẩu thì dùng mã này để đặt mật khẩu mới ngay. Mã chỉ hiện <b>một lần</b>: chép, tải về hoặc chụp màn hình rồi cất kỹ.
          </p>
        </div>
      </div>
      <p className="select-all rounded-[8px] bg-mat px-4 py-4 text-center font-mono text-2xl font-semibold tracking-[0.12em] sm:text-3xl">{ma}</p>
      <div className="flex flex-wrap gap-2">
        <Button
          type="button"
          variant="secondary"
          onClick={async () => {
            await navigator.clipboard.writeText(ma).catch(() => {});
            setDaChep(true);
            setDaLuu(true);
          }}
        >
          {daChep ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />} {daChep ? "Đã chép" : "Chép mã"}
        </Button>
        <Button type="button" variant="secondary" onClick={taiVe}>
          <Download className="h-4 w-4" /> Tải về
        </Button>
      </div>
      {onXong && (
        <>
          <label className="flex items-center gap-2 text-[15px]">
            <input type="checkbox" className="h-4 w-4" checked={daLuu} onChange={(e) => setDaLuu(e.target.checked)} />
            Tôi đã lưu mã này
          </label>
          <Button type="button" variant="dark" size="lg" className="w-full" disabled={!daLuu} onClick={onXong}>
            {nhanNut}
          </Button>
        </>
      )}
    </div>
  );
}

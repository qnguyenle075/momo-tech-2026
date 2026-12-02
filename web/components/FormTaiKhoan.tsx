"use client";

// Cài đặt → Tài khoản: đổi mật khẩu, tạo mã khôi phục mới. Không qua AI.
// Tài khoản thử nghiệm dùng chung cho giám khảo nên không đổi được mật khẩu.

import { LoaderCircle } from "lucide-react";
import { useState } from "react";
import { api, token } from "@/lib/api";
import MaKhoiPhuc from "./MaKhoiPhuc";
import OMatKhau from "./OMatKhau";
import { Button } from "./ui";

const o = "min-h-11 w-full rounded-[8px] border border-vach-dam bg-cotton px-3 text-[15px] text-in placeholder:text-muc-3";

export default function FormTaiKhoan({ tenDn: tenDau, thuNghiem }: { tenDn?: string | null; thuNghiem: boolean }) {
  const [tenDn, setTenDn] = useState(tenDau || "");
  const [cu, setCu] = useState("");
  const [moi, setMoi] = useState("");
  const [moi2, setMoi2] = useState("");
  const [dang, setDang] = useState<"" | "doi" | "ma">("");
  const [loi, setLoi] = useState("");
  const [xong, setXong] = useState("");
  const [moMa, setMoMa] = useState(false);
  const [mkMa, setMkMa] = useState("");
  const [ma, setMa] = useState("");

  if (thuNghiem)
    return (
      <p className="text-[15px] text-muc-2">
        Đây là tài khoản thử nghiệm dùng chung, nên không đổi được mật khẩu. Tài khoản tự đăng ký thì đổi mật khẩu và lấy mã khôi phục ở đây.
      </p>
    );

  async function doi(e: React.FormEvent) {
    e.preventDefault();
    setLoi("");
    setXong("");
    if (moi !== moi2) return setLoi("Hai lần nhập mật khẩu mới không khớp.");
    setDang("doi");
    try {
      const r = await api<{ token: string }>("/api/doi-mat-khau", { body: { ten_dang_nhap: tenDn, mat_khau_cu: cu, mat_khau_moi: moi } });
      token.set(r.token); // máy này vẫn đăng nhập; các máy khác phải đăng nhập lại
      setCu("");
      setMoi("");
      setMoi2("");
      setXong("Đã đổi mật khẩu. Các máy khác đang đăng nhập sẽ phải đăng nhập lại.");
    } catch (err) {
      setLoi((err as Error).message);
    } finally {
      setDang("");
    }
  }

  async function taoMa(e: React.FormEvent) {
    e.preventDefault();
    setLoi("");
    setDang("ma");
    try {
      const r = await api<{ ma_khoi_phuc: string }>("/api/ma-khoi-phuc", { body: { ten_dang_nhap: tenDn, mat_khau: mkMa } });
      setMa(r.ma_khoi_phuc);
      setMkMa("");
    } catch (err) {
      setLoi((err as Error).message);
    } finally {
      setDang("");
    }
  }

  return (
    <div className="space-y-6">
      <form onSubmit={doi} className="space-y-3">
        <label className="block">
          <span className="mb-1 block text-sm text-muc-2">Tên đăng nhập</span>
          <input className={o} value={tenDn} autoComplete="username" readOnly={!!tenDau} onChange={(e) => setTenDn(e.target.value)} />
        </label>
        <p className="pt-1 font-semibold">Đổi mật khẩu</p>
        <OMatKhau className={o} value={cu} onChange={setCu} placeholder="Mật khẩu hiện tại" autoComplete="current-password" />
        <OMatKhau className={o} value={moi} onChange={setMoi} placeholder="Mật khẩu mới (ít nhất 8 ký tự)" autoComplete="new-password" />
        <OMatKhau className={o} value={moi2} onChange={setMoi2} placeholder="Nhập lại mật khẩu mới" autoComplete="new-password"
          loi={!!moi2 && moi2 !== moi} />
        <div className="flex items-center gap-3">
          <Button type="submit" disabled={!!dang || !cu || !moi || !moi2}>
            {dang === "doi" && <LoaderCircle className="h-4 w-4 animate-spin" />} Đổi mật khẩu
          </Button>
          {xong && <span className="text-[15px] text-muc-2">{xong}</span>}
        </div>
      </form>

      <div className="border-t border-dashed border-vach pt-5">
        <p className="font-semibold">Mã khôi phục</p>
        <p className="mt-1 text-[15px] text-muc-2">
          Quên mật khẩu thì dùng mã khôi phục ở trang Đăng nhập để đặt mật khẩu mới ngay. Tạo mã mới thì mã cũ hết hiệu lực.
        </p>
        {ma ? (
          <div className="mt-4">
            <MaKhoiPhuc ma={ma} tenDn={tenDn} />
          </div>
        ) : moMa ? (
          <form onSubmit={taoMa} className="mt-3 space-y-3">
            <OMatKhau className={o} value={mkMa} onChange={setMkMa} placeholder="Nhập mật khẩu hiện tại để xác nhận" autoComplete="current-password" />
            <Button type="submit" disabled={!!dang || !mkMa}>
              {dang === "ma" && <LoaderCircle className="h-4 w-4 animate-spin" />} Tạo mã khôi phục mới
            </Button>
          </form>
        ) : (
          <Button type="button" variant="secondary" className="mt-3" onClick={() => setMoMa(true)}>
            Tạo mã khôi phục mới
          </Button>
        )}
      </div>
      {loi && (
        <p className="text-sm text-dau" role="alert">
          {loi}
        </p>
      )}
    </div>
  );
}

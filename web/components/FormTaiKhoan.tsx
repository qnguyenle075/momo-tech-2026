"use client";

// Cài đặt: hai mục riêng: Đổi mật khẩu và Mã khôi phục. Không qua AI.
// Tài khoản thử nghiệm dùng chung cho giám khảo nên không đổi được mật khẩu.

import { LoaderCircle } from "lucide-react";
import { useState } from "react";
import { api, token } from "@/lib/api";
import MaKhoiPhuc from "./MaKhoiPhuc";
import OMatKhau from "./OMatKhau";
import { Button } from "./ui";

const o = "min-h-11 w-full rounded-[8px] border border-vach-dam bg-cotton px-3 text-[15px] text-in placeholder:text-muc-3";

type Props = { tenDn?: string | null; thuNghiem: boolean };

const THU_NGHIEM = "Đây là tài khoản thử nghiệm dùng chung, nên không đổi được mật khẩu. Tài khoản tự đăng ký thì đổi ở đây.";

// Tài khoản cũ chưa lưu tên đăng nhập thì cho nhập; có rồi thì không hiện ô
function OTenDn({ tenDau, value, onChange }: { tenDau?: string | null; value: string; onChange: (v: string) => void }) {
  if (tenDau) return null;
  return (
    <input className={o} aria-label="Tên đăng nhập" placeholder="Tên đăng nhập" value={value} autoComplete="username"
      autoCapitalize="none" onChange={(e) => onChange(e.target.value)} />
  );
}

export function FormDoiMatKhau({ tenDn: tenDau, thuNghiem }: Props) {
  const [tenDn, setTenDn] = useState(tenDau || "");
  const [cu, setCu] = useState("");
  const [moi, setMoi] = useState("");
  const [moi2, setMoi2] = useState("");
  const [dang, setDang] = useState(false);
  const [loi, setLoi] = useState("");
  const [xong, setXong] = useState("");

  if (thuNghiem) return <p className="text-[15px] text-muc-2">{THU_NGHIEM}</p>;

  async function doi(e: React.FormEvent) {
    e.preventDefault();
    setLoi("");
    setXong("");
    if (moi !== moi2) return setLoi("Hai lần nhập mật khẩu mới không khớp.");
    setDang(true);
    try {
      const r = await api<{ token: string }>("/api/doi-mat-khau", { body: { ten_dang_nhap: tenDau || tenDn, mat_khau_cu: cu, mat_khau_moi: moi } });
      token.set(r.token); // máy này vẫn đăng nhập; các máy khác phải đăng nhập lại
      setCu("");
      setMoi("");
      setMoi2("");
      setXong("Đã đổi mật khẩu. Các máy khác đang đăng nhập sẽ phải đăng nhập lại.");
    } catch (err) {
      setLoi((err as Error).message);
    } finally {
      setDang(false);
    }
  }

  return (
    <form onSubmit={doi} className="space-y-3">
      <OTenDn tenDau={tenDau} value={tenDn} onChange={setTenDn} />
      <OMatKhau className={o} value={cu} onChange={setCu} placeholder="Mật khẩu hiện tại" autoComplete="current-password" />
      <OMatKhau className={o} value={moi} onChange={setMoi} placeholder="Mật khẩu mới (ít nhất 8 ký tự)" autoComplete="new-password" />
      <OMatKhau className={o} value={moi2} onChange={setMoi2} placeholder="Nhập lại mật khẩu mới" autoComplete="new-password"
        loi={!!moi2 && moi2 !== moi} />
      <div className="flex flex-wrap items-center gap-3 pt-1">
        <Button type="submit" disabled={dang || !cu || !moi || !moi2 || !(tenDau || tenDn)}>
          {dang && <LoaderCircle className="h-4 w-4 animate-spin" />} Đổi mật khẩu
        </Button>
        {xong && <span className="text-[15px] text-muc-2">{xong}</span>}
      </div>
      {loi && <p className="text-sm text-dau" role="alert">{loi}</p>}
    </form>
  );
}

export function FormMaKhoiPhuc({ tenDn: tenDau, thuNghiem }: Props) {
  const [tenDn, setTenDn] = useState(tenDau || "");
  const [moMa, setMoMa] = useState(false);
  const [mkMa, setMkMa] = useState("");
  const [ma, setMa] = useState("");
  const [dang, setDang] = useState(false);
  const [loi, setLoi] = useState("");

  if (thuNghiem) return <p className="text-[15px] text-muc-2">{THU_NGHIEM}</p>;

  async function taoMa(e: React.FormEvent) {
    e.preventDefault();
    setLoi("");
    setDang(true);
    try {
      const r = await api<{ ma_khoi_phuc: string }>("/api/ma-khoi-phuc", { body: { ten_dang_nhap: tenDau || tenDn, mat_khau: mkMa } });
      setMa(r.ma_khoi_phuc);
      setMkMa("");
    } catch (err) {
      setLoi((err as Error).message);
    } finally {
      setDang(false);
    }
  }

  return (
    <div>
      <p className="text-[15px] text-muc-2">
        Quên mật khẩu thì dùng mã khôi phục ở trang Đăng nhập để đặt mật khẩu mới ngay. Tạo mã mới thì mã cũ hết hiệu lực.
      </p>
      {ma ? (
        <div className="mt-4">
          <MaKhoiPhuc ma={ma} tenDn={tenDau || tenDn} />
        </div>
      ) : moMa ? (
        <form onSubmit={taoMa} className="mt-4 space-y-3">
          <OTenDn tenDau={tenDau} value={tenDn} onChange={setTenDn} />
          <OMatKhau className={o} value={mkMa} onChange={setMkMa} placeholder="Nhập mật khẩu hiện tại để xác nhận" autoComplete="current-password" />
          <Button type="submit" disabled={dang || !mkMa || !(tenDau || tenDn)}>
            {dang && <LoaderCircle className="h-4 w-4 animate-spin" />} Tạo mã khôi phục mới
          </Button>
        </form>
      ) : (
        <Button type="button" variant="secondary" className="mt-4" onClick={() => setMoMa(true)}>
          Tạo mã khôi phục mới
        </Button>
      )}
      {loi && <p className="mt-3 text-sm text-dau" role="alert">{loi}</p>}
    </div>
  );
}

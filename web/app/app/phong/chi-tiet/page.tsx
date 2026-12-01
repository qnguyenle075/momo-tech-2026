"use client";

import { ArrowLeft, ChevronRight, DoorOpen, LoaderCircle, Phone } from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { Button, ConDau, CongTo, PhongTag } from "@/components/ui";
import { api } from "@/lib/api";
import { kyThuong, ngayVN, tenHd, tenKy, vnd } from "@/lib/format";
import { daChotDu, loaiCanChot, useNhaTro } from "@/lib/nha-tro";

function ChiTiet() {
  const ma = (useSearchParams().get("ma") || "").toUpperCase();
  const { state } = useNhaTro();
  const p = state.phong.find((x) => x.ma === ma);

  if (!p)
    return (
      <p className="py-10 text-muc-2">
        Không tìm thấy phòng.{" "}
        <Link href="/app/phong" className="text-bien-700 underline">
          Về danh sách
        </Link>
      </p>
    );

  const hds = state.hoa_don.filter((h) => h.phong === ma).sort((a, b) => b.ky.localeCompare(a.ky));
  const conNo = hds.reduce((s, h) => s + Math.max(0, h.tong - h.da_thu), 0);
  const giaPhong = p.gia_phong ?? (state.nha_tro.bang_gia?.gia_phong as number | undefined);

  return (
    <>
      <Link href="/app/phong" className="mb-3 inline-flex items-center gap-1 text-sm text-muc-2 hover:text-muc">
        <ArrowLeft className="h-4 w-4" /> Phòng
      </Link>

      <div className="flex flex-wrap items-center gap-4 border-b-2 border-muc pb-4">
        <PhongTag ma={p.ma} lon />
        <div className="min-w-[11rem] flex-1">
          <h1 className="font-bien text-[2.25rem] leading-none sm:text-[2.875rem]">{p.ten_nguoi_thue || "Phòng trống"}</h1>
          <p className="mt-2 flex flex-wrap items-center gap-x-4 text-base text-muc-2">
            {p.ten_nguoi_thue && <span>{p.so_nguoi} người</span>}
            {p.ten_nguoi_thue &&
              Object.entries(p.so_luong_phi || {}).map(([ten, n]) => (
                <span key={ten}>
                  {ten}: {n}
                </span>
              ))}
            {giaPhong != null && <span>{vnd(giaPhong)}/tháng{p.gia_phong ? " (giá riêng)" : ""}</span>}
            {p.sdt && (
              <a href={`tel:${p.sdt}`} className="inline-flex items-center gap-1 text-muc underline">
                <Phone className="h-3.5 w-3.5" /> {p.sdt}
              </a>
            )}
          </p>
        </div>
        {conNo > 0 && <p className="w-full font-bien text-2xl sm:w-auto sm:text-right sm:text-3xl">
            <span className="block text-sm font-normal tracking-normal text-muc-3">Còn nợ</span>
            {vnd(conNo)}
          </p>}
      </div>

      <div className="mt-6 grid grid-cols-1 items-start gap-6 xl:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
        <section className="giay-cotton-phang min-w-0 px-6 py-6 sm:px-8">
          <h2 className="font-bien text-[1.75rem]">Công tơ</h2>
          <table className="mt-3 w-full text-base">
            <thead className="text-left text-sm text-muc-2">
              <tr>
                <th className="py-1 font-medium" />
                <th className="py-1 font-medium">Kỳ trước</th>
                <th className="py-1 font-medium">{tenKy(state.ky_hien_tai)}</th>
              </tr>
            </thead>
            <tbody>
              {loaiCanChot(state).map((l) => (
                <tr key={l} className="border-t border-dashed border-vach">
                  <td className="py-2 pr-3 font-semibold">{l === "dien" ? "Điện" : "Nước"}</td>
                  <td className="py-2 pr-3">
                    {p.chi_so_truoc[l] == null ? <span className="text-sm font-semibold">Chưa có chỉ số đầu</span> : <CongTo so={p.chi_so_truoc[l]} nho />}
                  </td>
                  <td className="py-2">{p.chi_so[l] == null ? <span className="text-sm text-vang">Chưa chốt</span> : <CongTo so={p.chi_so[l]} nho />}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {loaiCanChot(state).length === 1 && <p className="mt-1 text-sm text-muc-2">Nước tính theo người, không cần đồng hồ nước.</p>}
          {p.ten_nguoi_thue && !daChotDu(state, p) && (
            <Link href="/app/tro-ly" className="mt-3 inline-block font-medium text-bien-700 underline">
              Gửi ảnh công tơ cho Trợ lý
            </Link>
          )}

          <h2 className="mt-9 border-t border-vach pt-7 font-bien text-[1.75rem]">Các khoản {kyThuong(state.ky_hien_tai)}</h2>
          {p.du_kien?.tinh_duoc ? (
            <table className="mt-3 w-full text-base">
              <tbody>
                {p.du_kien.dong!.map((d) => (
                  <tr key={d.mo_ta} className="border-b border-dashed border-vach">
                    <td className="py-1.5 pr-3">{d.mo_ta}</td>
                    <td className="whitespace-nowrap py-1.5 text-right tabular-nums">{vnd(d.thanh_tien)}</td>
                  </tr>
                ))}
                <tr>
                  <td className="pt-2 font-bien text-xl font-semibold">Dự kiến</td>
                  <td className="pt-2 text-right font-bien text-xl font-semibold tabular-nums">{vnd(p.du_kien.tong!)}</td>
                </tr>
              </tbody>
            </table>
          ) : !p.ten_nguoi_thue ? (
            <p className="mt-2 rounded-md border-l-4 border-vach bg-mat px-3 py-2 text-[15px]">
              Phòng trống nên không lập hóa đơn. Có người thuê mới thì nhắn trợ lý, ví dụ “phòng {p.ma.slice(1)} có người mới tên
              Lan, 2 người”.
            </p>
          ) : (
            <p className="mt-2 rounded-md border-l-4 border-vang-vien bg-vang-nen px-3 py-2 text-[15px]">
              Chưa tính được hóa đơn kỳ này: {p.du_kien?.ly_do || "thiếu dữ liệu"}.
            </p>
          )}

        </section>

        <div className="flex min-w-0 flex-col gap-6">
        <section className="giay-cotton-phang px-6 py-6 sm:px-8">
          <h2 className="font-bien text-[1.75rem]">Hóa đơn</h2>
          {hds.length === 0 ? (
            <p className="mt-3 text-muc-2">Chưa có hóa đơn.</p>
          ) : (
            <ul className="mt-2 divide-y divide-vach border-y border-vach">
              {hds.map((h) => (
                <li key={h.ma_hd}>
                  <Link href={`/app/hoa-don/chi-tiet?ma=${h.ma_hd}`} className="flex items-center gap-3 px-1 py-4 text-base transition-colors duration-[120ms] hover:bg-mat">
                    <span className="flex-1 whitespace-nowrap">{tenHd(h)}</span>
                    <span className="font-bien text-xl font-semibold tabular-nums">{vnd(h.tong)}</span>
                    <ConDau trangThai={h.trang_thai} className="w-28 text-center" />
                    <ChevronRight className="h-4 w-4 text-muc-3" />
                  </Link>
                </li>
              ))}
            </ul>
          )}

        </section>
        <section className="giay-cotton-phang px-6 py-6 sm:px-8">
          <h2 className="font-bien text-[1.75rem]">Hợp đồng</h2>
          {(state.hop_dong || []).filter((x) => x.ma === p.ma).length === 0 ? (
            <p className="mt-2 text-[15px] text-muc-2">
              Chưa có hợp đồng. Nhắn{" "}
              <Link href="/app/tro-ly" className="font-medium text-muc underline">
                Trợ lý
              </Link>
              , ví dụ “làm hợp đồng {p.ma.toLowerCase().replace("p", "phòng ")} từ hôm nay, 12 tháng, cọc 1 tháng tiền phòng”.
            </p>
          ) : (
            <ul className="mt-2 divide-y divide-vach border-y border-vach">
              {(state.hop_dong || [])
                .filter((x) => x.ma === p.ma)
                .map((x) => (
                  <li key={x.id}>
                    <Link href={`/app/hop-dong?id=${x.id}`} className="flex items-center gap-3 px-1 py-3.5 text-[15px] transition-colors duration-[120ms] hover:bg-mat">
                      <span className="min-w-0 flex-1">
                        <span className="block font-semibold">{x.ten_nguoi_thue}</span>
                        <span className="text-muc-2">
                          {ngayVN(x.ngay_bat_dau)} đến {ngayVN(x.ngay_ket_thuc)}, cọc {vnd(x.tien_coc)}
                        </span>
                      </span>
                      <span className="shrink-0 font-medium underline underline-offset-4">Xem và in</span>
                    </Link>
                  </li>
                ))}
            </ul>
          )}
        </section>
        {p.ten_nguoi_thue && <TraPhong ma={p.ma} ten={p.ten_nguoi_thue} conNo={conNo} />}
        </div>
      </div>
    </>
  );
}

/** Người thuê dọn đi: chỉ khi đã trả đủ tiền. Xóa thông tin người thuê và mọi hóa đơn của phòng; chỉ số công tơ giữ nguyên. */
function TraPhong({ ma, ten, conNo }: { ma: string; ten: string; conNo: number }) {
  const { taiLai } = useNhaTro();
  const [dang, setDang] = useState(false);
  const [loi, setLoi] = useState("");

  async function traPhong() {
    if (
      !confirm(
        `${ten} trả phòng ${ma}?\n\nXóa tên, số điện thoại, số người, số xe và mọi hóa đơn của phòng. Phòng thành trống, chỉ giữ chỉ số công tơ. Không hoàn tác được.`,
      )
    )
      return;
    setDang(true);
    setLoi("");
    try {
      await api(`/api/phong/${ma}/tra-phong`, { body: {} });
      await taiLai();
    } catch (e) {
      setLoi((e as Error).message);
    } finally {
      setDang(false);
    }
  }

  return (
    <section className="giay-cotton-phang px-6 py-6 sm:px-8">
      <h2 className="font-bien text-[1.75rem]">Người thuê dọn đi</h2>
      <p className="mt-2 text-[15px] text-muc-2">
        Xóa thông tin {ten} và hóa đơn của phòng, phòng thành trống, chỉ giữ chỉ số công tơ. Muốn sửa từng mục (số điện thoại, số
        người), nhắn trợ lý.
      </p>
      {conNo > 0 && (
        <p className="mt-2 text-[15px] font-semibold">
          {ma} còn nợ {vnd(conNo)}. Thu đủ (ghi thu hoặc duyệt biên lai) rồi mới trả phòng được.
        </p>
      )}
      <Button variant="secondary" className="mt-4" onClick={traPhong} disabled={dang || conNo > 0}>
        {dang ? <LoaderCircle className="h-4 w-4 animate-spin" /> : <DoorOpen className="h-4 w-4" />} Trả phòng
      </Button>
      {loi && <p className="mt-2 text-sm text-dau">{loi}</p>}
    </section>
  );
}

export default function Page() {
  return (
    <Suspense>
      <ChiTiet />
    </Suspense>
  );
}

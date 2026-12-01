"use client";

import { ArrowLeft, Banknote, Check, Copy, ExternalLink, LoaderCircle, Undo2 } from "lucide-react";
import Link from "next/link";
import AnhS3 from "@/components/AnhS3";
import { useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { Button, ConDau, PhongTag } from "@/components/ui";
import VietQR from "@/components/VietQR";
import { api } from "@/lib/api";
import { ngayGio, tenHd, vnd } from "@/lib/format";
import { guiChoNguoiThue } from "@/lib/gui-link";
import { useNhaTro } from "@/lib/nha-tro";

function ChiTiet() {
  const ma = useSearchParams().get("ma") || "";
  const { state, taiLai } = useNhaTro();
  const [daChep, setDaChep] = useState(false);
  const [hoiThu, setHoiThu] = useState(false);
  const [hoiHuy, setHoiHuy] = useState(false);
  const [dang, setDang] = useState(false);
  const [loi, setLoi] = useState("");
  const h = state.hoa_don.find((x) => x.ma_hd === ma);

  if (!h)
    return (
      <p className="py-10 text-muc-2">
        Không tìm thấy hóa đơn.{" "}
        <Link href="/app/hoa-don" className="text-bien-700 underline">
          Về danh sách
        </Link>
      </p>
    );

  const conLai = h.tong - h.da_thu;
  const nh = state.nha_tro.ngan_hang;

  async function thuTienMat() {
    setDang(true);
    setLoi("");
    try {
      await api(`/api/hoa-don/${h!.ma_hd}/thu`, { body: { so_tien: conLai } });
      await taiLai();
      setHoiThu(false);
    } catch (e) {
      setLoi((e as Error).message);
    } finally {
      setDang(false);
    }
  }

  // Ghi nhầm "đã thu": đưa hóa đơn về chưa thu. Khoản chuyển khoản đã khớp thì giao dịch quay về "Chưa khớp" ở Tiền về.
  async function huyThu() {
    setDang(true);
    setLoi("");
    try {
      await api(`/api/hoa-don/${h!.ma_hd}/huy-thu`, { body: {} });
      await taiLai();
      setHoiHuy(false);
    } catch (e) {
      setLoi((e as Error).message);
    } finally {
      setDang(false);
    }
  }

  return (
    <>
      <Link href="/app/hoa-don" className="mb-3 inline-flex items-center gap-1 text-sm text-muc-2 hover:text-muc">
        <ArrowLeft className="h-4 w-4" /> Hóa đơn
      </Link>

      {/* Dấu ấn: tờ hóa đơn bằng giấy cotton đặt trên mặt bàn, con dấu "Đã thu" ép mực san hô */}
      <div className="ban grid grid-cols-1 gap-8 rounded-xl p-4 sm:p-8 lg:grid-cols-[minmax(0,1fr)_280px]">
        {/* Tờ hóa đơn */}
        <article className="giay-cotton relative p-6 sm:p-9">
          {/* con dấu nằm cùng hàng với tiêu đề, xuống dòng khi hẹp: không bao giờ đè lên chữ */}
          <div className="flex flex-wrap items-start justify-between gap-x-4 gap-y-3">
            <div className="flex items-center gap-3">
              <PhongTag ma={h.phong} lon />
              <div>
                <p className="whitespace-nowrap font-bien text-[1.6rem] font-semibold leading-none sm:text-3xl">{tenHd(h)}</p>
                <p className="mt-1 text-muc-2">{h.ten_nguoi_thue}</p>
              </div>
            </div>
            <ConDau trangThai={h.trang_thai} lon className="mt-1" />
          </div>

          <table className="mt-6 w-full text-[15px]">
            <tbody>
              {h.dong.map((d) => (
                <tr key={d.ma} className="border-b border-dashed border-vach">
                  <td className="py-2 pr-3">{d.mo_ta}</td>
                  <td className="whitespace-nowrap py-2 text-right tabular-nums">{vnd(d.thanh_tien)}</td>
                </tr>
              ))}
              <tr>
                <td className="pt-3 font-bien text-2xl font-semibold">Tổng</td>
                <td className="pt-3 text-right font-bien text-2xl font-semibold tabular-nums">{vnd(h.tong)}</td>
              </tr>
              {h.da_thu > 0 && (
                <tr className="text-muc-2">
                  <td className="py-1">Đã thu</td>
                  <td className="py-1 text-right tabular-nums">−{vnd(h.da_thu)}</td>
                </tr>
              )}
              {conLai > 0 && h.da_thu > 0 && (
                <tr className="font-semibold text-muc">
                  <td>Còn lại</td>
                  <td className="text-right tabular-nums">{vnd(conLai)}</td>
                </tr>
              )}
            </tbody>
          </table>
          <p className="mt-4 text-sm text-muc-2">
            Nội dung chuyển khoản: <b className="font-mono text-muc">{h.ma_hd}</b>
          </p>
        </article>

        {/* Thao tác */}
        <div className="space-y-3">
          {conLai > 0 && nh && <VietQR bin={nh.bin} soTk={nh.so_tk} soTien={conLai} noiDung={h.ma_hd} />}
          <Button
            className="w-full"
            onClick={async () => setDaChep((await guiChoNguoiThue(h)) === "da_chep")}
          >
            {daChep ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
            {daChep ? "Đã chép link và lời nhắn" : "Gửi cho người thuê"}
          </Button>
          <a href={`/hoa-don?t=${h.token}`} target="_blank" className="block">
            <Button variant="secondary" className="w-full">
              <ExternalLink className="h-4 w-4" /> Xem như người thuê
            </Button>
          </a>
          {conLai > 0 &&
            (hoiThu ? (
              <div className="rounded-md border border-vach p-3 text-sm">
                <p>
                  Xác nhận đã nhận tiền mặt <b>{vnd(conLai)}</b> của {h.phong}?
                </p>
                <div className="mt-2 flex gap-2">
                  <Button size="sm" variant="dark" onClick={thuTienMat} disabled={dang}>
                    {dang && <LoaderCircle className="h-4 w-4 animate-spin" />} Đúng, đã nhận
                  </Button>
                  <Button size="sm" variant="ghost" onClick={() => setHoiThu(false)} disabled={dang}>
                    Thôi
                  </Button>
                </div>
              </div>
            ) : (
              <Button variant="ghost" className="w-full" onClick={() => setHoiThu(true)}>
                <Banknote className="h-4 w-4" /> Đã thu tiền mặt
              </Button>
            ))}
          {h.da_thu > 0 &&
            (hoiHuy ? (
              <div className="rounded-md border border-vach p-3 text-sm">
                <p>
                  Bỏ <b>{vnd(h.da_thu)}</b> đang ghi đã thu, đưa hóa đơn {h.phong} về chưa thu? Khoản chuyển khoản (nếu có) quay về
                  “Chưa khớp” ở trang Tiền về, không bị xóa.
                </p>
                <div className="mt-2 flex gap-2">
                  <Button size="sm" variant="dark" onClick={huyThu} disabled={dang}>
                    {dang && <LoaderCircle className="h-4 w-4 animate-spin" />} Đúng, chưa thu
                  </Button>
                  <Button size="sm" variant="ghost" onClick={() => setHoiHuy(false)} disabled={dang}>
                    Thôi
                  </Button>
                </div>
              </div>
            ) : (
              <Button variant="ghost" className="w-full" onClick={() => setHoiHuy(true)}>
                <Undo2 className="h-4 w-4" /> Hủy ghi thu
              </Button>
            ))}
          {/* Biên lai người thuê đã gửi: luôn xem lại được để chủ trọ tự đối chiếu (cả sau khi duyệt hay bỏ) */}
          {h.bien_lai_ds && h.bien_lai_ds.length > 0 && (
            <section className="giay-cotton-phang p-3">
              <p className="text-sm font-semibold">Biên lai người thuê gửi ({h.bien_lai_ds.length})</p>
              <ul className="mt-2 grid grid-cols-2 gap-3">
                {[...h.bien_lai_ds].reverse().map((b) => (
                  <li key={b.key} className="min-w-0">
                    <AnhS3
                      s3Key={b.key}
                      alt={`Biên lai gửi lúc ${ngayGio(b.luc)}`}
                      className="aspect-[3/4] w-full ring-1 ring-muc/10"
                      onClick={(url) => window.open(url, "_blank", "noopener")}
                    />
                    <p className="mt-1 text-xs text-muc-3">{ngayGio(b.luc)}</p>
                    {b.so_tien_doc != null && <p className="truncate text-xs tabular-nums">{vnd(b.so_tien_doc)}</p>}
                  </li>
                ))}
              </ul>
              <p className="mt-2 text-xs text-muc-3">Bấm vào ảnh để xem to và đối chiếu với app ngân hàng.</p>
            </section>
          )}
          {h.bien_lai_cho && h.trang_thai !== "da_thu" && (
            <Link href="/app/duyet" className="giay-cotton-phang block p-3 text-sm">
              <b>Người thuê đã gửi biên lai.</b> Xem và duyệt ở Chờ duyệt.
            </Link>
          )}
          {loi && <p className="text-sm text-dau">{loi}</p>}
          {!nh && (
            <p className="text-sm text-muc-2">
              Chưa có mã QR vì chưa cài tài khoản nhận tiền.{" "}
              <Link href="/app/cai-dat" className="font-medium text-bien-700 underline">
                Cài đặt
              </Link>
            </p>
          )}
        </div>
      </div>
    </>
  );
}

export default function Page() {
  return (
    <Suspense>
      <ChiTiet />
    </Suspense>
  );
}

"use client";

// Hợp đồng thuê phòng: điều khoản là MẪU CỐ ĐỊNH ở đây (AI không viết điều khoản); tên, giá, phí, ngày, cọc lấy từ bản ghi
// hợp đồng chủ trọ đã duyệt. In ra ký tay: khi in, khung ứng dụng (thanh bên, thanh dưới) tự ẩn.
// Bên cho thuê: thông tin chủ trọ điền ở Cài đặt. Bên thuê: người thuê tự ghi CCCD, ngày sinh, địa chỉ lên bản in.

import { ArrowLeft, Check, Printer, Trash2 } from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { Button } from "@/components/ui";
import { api } from "@/lib/api";
import { docTien, ngayVN, vnd } from "@/lib/format";
import { useNhaTro } from "@/lib/nha-tro";
import type { HopDong } from "@/lib/types";

type Phi = { ten: string; so_tien: number; tinh_theo?: string; theo_nguoi?: boolean; don_vi?: string | null };

/** Dòng chấm để ghi tay khi chưa có thông tin. */
function Cham({ v, rong = "14rem" }: { v?: string | null; rong?: string }) {
  if (v) return <b>{v}</b>;
  return <span className="inline-block border-b border-dotted border-muc align-bottom" style={{ width: rong }} aria-label="để trống, ghi tay" />;
}

function CacKhoan({ h }: { h: HopDong }) {
  const bg = h.bang_gia as { don_gia_dien?: number; cach_tinh_nuoc?: string; don_gia_nuoc?: number; phi_co_dinh?: Phi[] };
  const phi = bg.phi_co_dinh || [];
  return (
    <ul className="ml-5 list-disc space-y-0.5">
      <li>
        Tiền phòng: <b>{vnd(h.gia_phong)}/tháng</b> ({docTien(h.gia_phong).toLowerCase()}).
      </li>
      {bg.don_gia_dien != null && (
        <li>
          Tiền điện: {vnd(bg.don_gia_dien)}/số (kWh), tính theo chỉ số công tơ của phòng.
        </li>
      )}
      {bg.don_gia_nuoc != null && (
        <li>
          Tiền nước: {vnd(bg.don_gia_nuoc)}/{bg.cach_tinh_nuoc === "theo_khoi" ? "khối (m³), theo đồng hồ nước của phòng" : "người/tháng"}.
        </li>
      )}
      {phi.map((f) => {
        const theo = f.tinh_theo ?? (f.theo_nguoi ? "nguoi" : "phong");
        const dv = theo === "so_luong" ? f.don_vi || "chiếc" : theo === "nguoi" ? "người" : "phòng";
        const sl = theo === "so_luong" ? h.so_luong_phi?.[f.ten] : undefined;
        return (
          <li key={f.ten}>
            {f.ten}: {vnd(f.so_tien)}/{dv}/tháng{sl != null ? ` (hiện tại ${sl} ${dv})` : ""}.
          </li>
        );
      })}
    </ul>
  );
}

function VanBan({ h }: { h: HopDong }) {
  const a = h.chu_tro || {};
  return (
    // kiểu văn bản hành chính: tiêu đề điều cùng cỡ chữ thân, in đậm; đoạn văn hết bề ngang (bỏ kiểu tiêu đề lớn mặc định)
    <article className="giay-cotton mx-auto max-w-[52rem] px-8 py-10 text-[16px] leading-relaxed text-in sm:px-14 sm:py-14 print:max-w-none print:bg-none print:px-0 print:py-0 print:text-[13pt] print:shadow-none font-van-ban [&_h1]:font-van-ban [&_h2]:max-w-none [&_h2]:font-van-ban [&_h2]:text-[1em] [&_h2]:font-bold [&_h2]:leading-snug [&_h2]:tracking-normal [&_p]:max-w-none">
      <header className="text-center">
        <p className="font-semibold">CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM</p>
        <p className="font-semibold">Độc lập - Tự do - Hạnh phúc</p>
        <p className="mx-auto mt-1 w-40 border-t border-muc" />
        <h1 className="mt-7 font-bien text-[1.6rem] leading-tight">HỢP ĐỒNG THUÊ PHÒNG TRỌ</h1>
      </header>

      <div className="mt-6 space-y-1">
        <p>- Căn cứ Bộ luật Dân sự số 91/2015/QH13 ngày 24/11/2015;</p>
        <p>- Căn cứ nhu cầu và sự thỏa thuận của hai bên.</p>
        <p className="pt-2">
          Hôm nay, ngày <Cham rong="2.5rem" /> tháng <Cham rong="2.5rem" /> năm <Cham rong="3.5rem" />, tại <Cham v={a.dia_chi_nha_tro} rong="16rem" />
          , chúng tôi gồm:
        </p>
      </div>

      <section className="mt-5">
        <h2 className="font-semibold">BÊN CHO THUÊ (Bên A)</h2>
        <p>
          Ông/Bà: <Cham v={a.ho_ten} /> Ngày sinh: <Cham v={a.ngay_sinh} rong="7rem" />
        </p>
        <p>
          CCCD số: <Cham v={a.cccd} rong="10rem" /> cấp ngày <Cham v={a.ngay_cap} rong="7rem" /> tại <Cham v={a.noi_cap} rong="10rem" />
        </p>
        <p>
          Địa chỉ thường trú: <Cham v={a.dia_chi} rong="22rem" />
        </p>
        <p>
          Điện thoại: <Cham v={a.sdt} rong="10rem" />
        </p>
      </section>

      <section className="mt-4">
        <h2 className="font-semibold">BÊN THUÊ (Bên B)</h2>
        <p>
          Ông/Bà: <Cham v={h.ten_nguoi_thue} /> Ngày sinh: <Cham rong="7rem" />
        </p>
        <p>
          CCCD số: <Cham rong="10rem" /> cấp ngày <Cham rong="7rem" /> tại <Cham rong="10rem" />
        </p>
        <p>
          Địa chỉ thường trú: <Cham rong="22rem" />
        </p>
        <p>
          Điện thoại: <Cham v={h.sdt_nguoi_thue} rong="10rem" />
        </p>
      </section>

      <p className="mt-4">Hai bên thống nhất ký hợp đồng thuê phòng trọ với các điều khoản sau:</p>

      <section className="mt-4 space-y-1.5">
        <h2 className="font-semibold">Điều 1. Phòng cho thuê</h2>
        <p>
          Bên A cho Bên B thuê phòng <b>{h.ma}</b>
          {h.nha_tro ? `, ${h.nha_tro}` : ""}
          {a.dia_chi_nha_tro ? `, địa chỉ ${a.dia_chi_nha_tro}` : ""}, để ở. Số người ở: <b>{h.so_nguoi}</b> người. Thay đổi số người ở
          phải báo Bên A.
        </p>
      </section>

      <section className="mt-4 space-y-1.5">
        <h2 className="font-semibold">Điều 2. Thời hạn thuê</h2>
        <p>
          <b>{h.thoi_han_thang} tháng</b>, từ ngày <b>{ngayVN(h.ngay_bat_dau)}</b> đến hết ngày <b>{ngayVN(h.ngay_ket_thuc)}</b>. Hết
          hạn, hai bên có thể gia hạn bằng thỏa thuận.
        </p>
      </section>

      <section className="mt-4 space-y-1.5">
        <h2 className="font-semibold">Điều 3. Giá thuê và các khoản phí</h2>
        <CacKhoan h={h} />
        <p>
          Bên B thanh toán tiền tháng trước ngày <b>{h.ngay_thu_tien}</b> hằng tháng, theo hóa đơn Bên A gửi (chuyển khoản theo mã VietQR
          trên hóa đơn hoặc tiền mặt). Bên A báo trước ít nhất 30 ngày nếu thay đổi giá.
        </p>
      </section>

      <section className="mt-4 space-y-1.5">
        <h2 className="font-semibold">Điều 4. Tiền đặt cọc</h2>
        {h.tien_coc > 0 ? (
          <p>
            Bên B đặt cọc <b>{vnd(h.tien_coc)}</b> ({docTien(h.tien_coc).toLowerCase()}). Khi hết hạn hoặc chấm dứt hợp đồng đúng thỏa
            thuận, Bên A trả lại tiền cọc sau khi trừ các khoản Bên B còn nợ và chi phí sửa chữa hư hỏng do Bên B gây ra (nếu có).
            Bên B tự ý chấm dứt hợp đồng trước hạn mà không báo trước theo Điều 7 thì không được trả lại tiền cọc.
          </p>
        ) : (
          <p>Hai bên thỏa thuận không đặt cọc.</p>
        )}
      </section>

      <section className="mt-4 space-y-1.5">
        <h2 className="font-semibold">Điều 5. Quyền và nghĩa vụ của Bên A</h2>
        <ul className="ml-5 list-disc space-y-0.5">
          <li>Giao phòng và trang thiết bị cho Bên B đúng thỏa thuận; bảo đảm điện, nước sinh hoạt.</li>
          <li>Sửa chữa hư hỏng không do lỗi của Bên B trong thời gian hợp lý.</li>
          <li>Thu tiền thuê và các khoản phí theo Điều 3; lập hóa đơn rõ từng khoản.</li>
          <li>Không tự ý vào phòng khi chưa được Bên B đồng ý, trừ trường hợp khẩn cấp.</li>
        </ul>
      </section>

      <section className="mt-4 space-y-1.5">
        <h2 className="font-semibold">Điều 6. Quyền và nghĩa vụ của Bên B</h2>
        <ul className="ml-5 list-disc space-y-0.5">
          <li>Sử dụng phòng đúng mục đích để ở; giữ gìn phòng và tài sản; giữ vệ sinh, trật tự chung.</li>
          <li>Thanh toán đầy đủ, đúng hạn tiền thuê và các khoản phí.</li>
          <li>Không tự ý sửa chữa, cải tạo phòng; không cho người khác thuê lại khi chưa được Bên A đồng ý.</li>
          <li>Thực hiện đăng ký tạm trú theo quy định; tuân thủ quy định về phòng cháy chữa cháy.</li>
          <li>Bồi thường hư hỏng do mình gây ra; trả lại phòng khi hết hạn hợp đồng.</li>
        </ul>
      </section>

      <section className="mt-4 space-y-1.5">
        <h2 className="font-semibold">Điều 7. Chấm dứt hợp đồng</h2>
        <p>
          Bên muốn chấm dứt hợp đồng trước hạn phải báo cho bên kia trước ít nhất 30 ngày. Hợp đồng chấm dứt khi hết hạn mà không gia
          hạn, khi hai bên thỏa thuận, hoặc khi một bên vi phạm nghiêm trọng nghĩa vụ đã cam kết. Khi trả phòng, Bên B thanh toán đủ
          các khoản còn nợ.
        </p>
      </section>

      <section className="mt-4 space-y-1.5">
        <h2 className="font-semibold">Điều 8. Điều khoản chung</h2>
        <p>
          Hai bên cam kết thực hiện đúng hợp đồng; tranh chấp được giải quyết bằng thương lượng, không thành thì đưa ra cơ quan có
          thẩm quyền. Hợp đồng lập thành 02 bản, mỗi bên giữ 01 bản, có giá trị như nhau.
        </p>
      </section>

      <div className="mt-10 grid grid-cols-2 gap-8 text-center print:break-inside-avoid">
        <div>
          <p className="font-semibold">BÊN A</p>
          <p className="text-sm text-muc-2">(Ký, ghi rõ họ tên)</p>
          <div className="h-24" />
          <p className="font-semibold">{a.ho_ten || ""}</p>
        </div>
        <div>
          <p className="font-semibold">BÊN B</p>
          <p className="text-sm text-muc-2">(Ký, ghi rõ họ tên)</p>
          <div className="h-24" />
          <p className="font-semibold">{h.ten_nguoi_thue}</p>
        </div>
      </div>
    </article>
  );
}

function TrangHopDong() {
  const id = useSearchParams().get("id");
  const { state, taiLai } = useNhaTro();
  const router = useRouter();
  const [dang, setDang] = useState(false);
  const daDuyet = (state.hop_dong || []).find((x) => x.id === id);
  // Bản nháp chưa duyệt (bấm "Xem trước" trong khung chat): dựng hợp đồng từ bản nháp và thông tin chủ trọ hiện tại
  const nhap = state.ban_nhap.find((n) => n.id === id && n.loai === "hop_dong");
  const h: HopDong | undefined =
    daDuyet ??
    (nhap
      ? ({ ...(nhap.payload as unknown as HopDong), id: nhap.id, tao_luc: nhap.tao_luc, nha_tro: state.nha_tro.ten, chu_tro: state.nha_tro.chu_tro || {} } as HopDong)
      : undefined);

  if (!h)
    return (
      <p className="py-10 text-muc-2">
        Không tìm thấy hợp đồng.{" "}
        <Link href="/app/phong" className="underline">
          Về danh sách phòng
        </Link>
      </p>
    );

  async function duyet() {
    setDang(true);
    try {
      await api(`/api/nhap/${h!.id}/duyet`, { body: {} });
      await taiLai(); // mã hợp đồng = mã bản nháp: trang này tự chuyển sang hợp đồng đã duyệt
    } finally {
      setDang(false);
    }
  }

  async function xoa() {
    if (!confirm(`Xóa hợp đồng ${h!.ma} của ${h!.ten_nguoi_thue}? Bản đã in vẫn có giá trị; chỉ xóa bản lưu trong app.`)) return;
    setDang(true);
    try {
      await api(`/api/hop-dong/${h!.id}/xoa`, { body: {} });
      await taiLai();
      router.push(`/app/phong/chi-tiet?ma=${h!.ma}`);
    } finally {
      setDang(false);
    }
  }

  return (
    <div>
      <div className="mb-5 flex flex-wrap items-center justify-between gap-3 print:hidden">
        <Link href={`/app/phong/chi-tiet?ma=${h.ma}`} className="inline-flex items-center gap-1 text-sm text-muc-2 hover:text-muc">
          <ArrowLeft className="h-4 w-4" /> Phòng {h.ma}
        </Link>
        {daDuyet ? (
          <div className="flex gap-2">
            <Button variant="secondary" onClick={xoa} disabled={dang}>
              <Trash2 className="h-4 w-4" /> Xóa
            </Button>
            <Button onClick={() => window.print()}>
              <Printer className="h-4 w-4" /> In / Lưu PDF
            </Button>
          </div>
        ) : (
          <div className="flex gap-2">
            <Button onClick={duyet} disabled={dang}>
              <Check className="h-4 w-4" /> Duyệt hợp đồng
            </Button>
          </div>
        )}
      </div>
      {!daDuyet && (
        <p className="giay-cotton-phang mb-5 p-3 text-[15px] print:hidden">
          <b>Bản nháp, chưa có hiệu lực.</b> Xem lại rồi bấm Duyệt hợp đồng
          {(nhap?.phu_thuoc?.length ?? 0) > 0 ? " (duyệt luôn thông tin người thuê đi kèm)" : ""}; sau đó mới in được.
        </p>
      )}
      <p className="mb-5 text-sm text-muc-2 print:hidden">
        Mẫu hợp đồng tham khảo, không phải tư vấn pháp lý. In 2 bản; người thuê tự ghi ngày sinh, CCCD, địa chỉ rồi hai bên ký.
      </p>
      <VanBan h={h} />
    </div>
  );
}

export default function Trang() {
  return (
    <Suspense>
      <TrangHopDong />
    </Suspense>
  );
}

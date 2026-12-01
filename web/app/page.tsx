// Trang giới thiệu. Theo Hallmark (github.com/Nutlope/hallmark): hero vừa một màn hình 1280×800 (tiêu đề, một câu, một nút),
// dấu ấn là tờ hóa đơn có con dấu; bên dưới cho xem thứ thật (câu nhắn thật, ảnh chụp thật của sản phẩm với dữ liệu thử),
// không khối ô icon, không số liệu bịa, kết thúc bằng việc khách đến để làm: vào sổ nhà trọ.

import Link from "next/link";
import { ConDau, CongTo, Logo, PhongTag } from "@/components/ui";

// Câu chủ trọ nhắn và việc trợ lý làm: đúng định dạng bản nháp của hệ thống (số liệu của tài khoản thử nghiệm)
const NHAN = [
  ["“phòng 3 điện 11718”", "Bản nháp: điện P3 tháng 11/2026, 11630 → 11718, dùng 88 số"],
  ["“trừ phòng 4 150k tiền bóng đèn”", "Bản nháp: P4 tháng 11/2026, trừ 150.000đ"],
  ["“ai còn nợ?”", "P2 còn 2.873.000đ, P5 còn 500.000đ, kèm tin nhắc để gửi Zalo"],
];

/** Dấu ấn: tờ hóa đơn phòng 3 có mặt số công tơ và con dấu "Đã thu". */
function ToHoaDon() {
  const dong = [
    ["Tiền phòng", "2.800.000đ"],
    ["Điện (11630 → 11718)", "308.000đ"],
    ["Nước (3 người)", "300.000đ"],
    ["Wifi", "50.000đ"],
    ["Rác (3 người)", "60.000đ"],
  ];
  return (
    <figure className="relative mx-auto w-full max-w-[420px] rotate-1 rounded-md border border-vach bg-giay p-6 shadow-[0_24px_48px_-24px_color-mix(in_oklch,var(--color-muc)_40%,transparent)]">
      <div className="flex items-center gap-3">
        <PhongTag ma="P3" lon />
        <div>
          <p className="font-bien text-3xl font-semibold leading-none">Tháng 11/2026</p>
          <p className="mt-1 text-sm text-muc-2">Lê Hoàng Cường</p>
          <ConDau trangThai="da_thu" className="mt-2 sm:hidden" />
        </div>
      </div>
      <div className="mt-5 flex items-center justify-between gap-3 rounded-md bg-mat px-3 py-2">
        <span className="text-sm text-muc-2">Công tơ điện</span>
        <CongTo so={11718} do="3" nho />
      </div>
      <table className="mt-4 w-full text-[15px]">
        <tbody>
          {dong.map(([k, v]) => (
            <tr key={k} className="border-b border-dashed border-vach">
              <td className="py-1.5">{k}</td>
              <td className="py-1.5 text-right tabular-nums">{v}</td>
            </tr>
          ))}
          <tr>
            <td className="pt-3 font-bien text-2xl font-semibold">Tổng</td>
            <td className="pt-3 text-right font-bien text-2xl font-semibold tabular-nums">3.518.000đ</td>
          </tr>
        </tbody>
      </table>
      {/* máy tính: đóng nghiêng ở góc; điện thoại: nằm dưới tên (góc quá hẹp, đè lên chữ) */}
      <span className="absolute right-7 top-9 hidden scale-[1.4] sm:block">
        <ConDau trangThai="da_thu" />
      </span>
      <figcaption className="sr-only">Hóa đơn mẫu phòng 3 tháng 11/2026, đã thu</figcaption>
    </figure>
  );
}

function VaoSo({ className = "" }: { className?: string }) {
  return (
    <Link
      href="/dang-nhap"
      className={`inline-flex min-h-12 items-center whitespace-nowrap rounded-md bg-bien-700 px-6 py-3 text-base font-semibold text-tren-bien transition-colors hover:bg-bien-800 active:translate-y-px ${className}`}
    >
      Vào sổ nhà trọ
    </Link>
  );
}

export default function Home() {
  return (
    <main className="flex-1">
      <div className="mx-auto max-w-6xl px-5">
        <header className="flex items-center justify-between py-5">
          <Logo />
          <Link href="/dang-nhap" className="rounded-md px-3 py-2 text-[15px] font-medium text-muc-2 hover:bg-mat-2 hover:text-muc">
            Đăng nhập
          </Link>
        </header>

        {/* Hero: vừa một màn hình, chữ bên trái, tờ hóa đơn bên phải */}
        <section className="grid min-h-[calc(100svh-5.5rem)] items-center gap-12 pb-12 pt-4 lg:max-h-[760px] lg:grid-cols-[minmax(0,1.05fr)_minmax(0,1fr)]">
          <div>
            <h1 className="font-bien text-6xl font-semibold leading-[1.02] sm:text-7xl lg:text-[88px]">Thu tiền trọ trong vài phút</h1>
            <p className="mt-6 max-w-[34ch] text-xl leading-relaxed text-muc-2">Chụp công tơ, nhắn một câu. Hóa đơn và mã QR tự lập.</p>
            <div className="mt-9 flex flex-wrap items-center gap-x-5 gap-y-3">
              <VaoSo />
              <p className="max-w-[30ch] text-sm text-muc-3">Ban giám khảo: dùng tài khoản thử nghiệm trong hướng dẫn.</p>
            </div>
          </div>
          <ToHoaDon />
        </section>
      </div>

      {/* Câu nhắn thật và việc trợ lý làm */}
      <section className="border-y border-vach bg-mat">
        <div className="mx-auto grid max-w-6xl gap-10 px-5 py-24 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
          <h2 className="font-bien text-5xl font-semibold leading-[1.05]">Nhắn như nhắn tin</h2>
          <dl className="divide-y divide-vach border-y border-muc">
            {NHAN.map(([cau, viec]) => (
              <div key={cau} className="grid gap-1 py-5 sm:grid-cols-[minmax(0,2fr)_minmax(0,3fr)] sm:gap-6">
                <dt className="font-bien text-2xl font-semibold">{cau}</dt>
                <dd className="text-[17px] leading-relaxed text-muc-2">{viec}</dd>
              </div>
            ))}
          </dl>
        </div>
      </section>

      {/* Ảnh chụp thật: màn Tổng quan */}
      <section className="mx-auto max-w-6xl px-5 py-24">
        <div className="max-w-[46ch] lg:max-w-none">
          <h2 className="font-bien text-5xl font-semibold leading-[1.05]">Cả dãy phòng trên một màn hình</h2>
          <p className="mt-4 max-w-[52ch] text-lg leading-relaxed text-muc-2">Ai chưa chốt số, ai còn nợ, hóa đơn nào chưa lập: nhìn là biết, bấm vào là làm.</p>
        </div>
        <figure className="mt-10 overflow-hidden rounded-lg border border-vach">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/anh/tong-quan.jpg" width={2560} height={1120} loading="lazy" alt="Màn Tổng quan: số tiền còn phải thu và dãy cửa phòng P1 đến P6 với mặt số công tơ" className="h-auto w-full" />
        </figure>
      </section>

      {/* Ảnh chụp thật: trang người thuê nhận được */}
      <section className="border-t border-vach">
        <div className="mx-auto grid max-w-6xl items-center gap-12 px-5 py-24 md:grid-cols-[minmax(0,5fr)_minmax(0,6fr)]">
          <figure className="mx-auto w-full max-w-[320px] overflow-hidden rounded-[28px] border-[6px] border-muc">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src="/anh/nguoi-thue.jpg" width={780} height={1520} loading="lazy" alt="Trang hóa đơn người thuê mở trên điện thoại: từng khoản tiền và mã VietQR" className="h-auto w-full" />
          </figure>
          <div className="max-w-[42ch]">
            <h2 className="font-bien text-5xl font-semibold leading-[1.05]">Người thuê nhận một link</h2>
            <p className="mt-4 text-lg leading-relaxed text-muc-2">
              Mở ra là thấy từng khoản và mã VietQR đúng số tiền. Chuyển khoản có mã hóa đơn thì tự đánh dấu đã thu.
            </p>
          </div>
        </div>
      </section>

      {/* Kết: điều quan trọng nhất, và việc khách đến để làm */}
      <section className="bg-muc text-tren-bien">
        <div className="mx-auto max-w-6xl px-5 py-24">
          <p className="max-w-[22ch] font-bien text-5xl font-semibold leading-[1.05] sm:text-6xl">Trợ lý chỉ soạn nháp. Bạn bấm Duyệt mới có hiệu lực.</p>
          <p className="mt-5 max-w-[52ch] text-lg text-tren-bien/80">Tiền do bảng giá của bạn tính bằng máy tính. AI không tự cộng trừ.</p>
          <VaoSo className="mt-9" />
        </div>
      </section>

      <footer className="mx-auto max-w-6xl px-5 py-8 text-sm text-muc-2">
        <p>Bài dự thi MoMo Tech Contest 2026. Dữ liệu trong các tài khoản thử nghiệm là dữ liệu giả.</p>
        <p>Chạy trên Amazon Nova, Amazon Bedrock AgentCore, AWS Lambda và DynamoDB.</p>
      </footer>
    </main>
  );
}

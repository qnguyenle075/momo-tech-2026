// Trang giới thiệu, theme Coral (Hallmark). Hero "Desk": giấy tờ của chủ trọ trên mặt bàn nỉ, sáng từ trái:
// tờ hóa đơn cotton có con dấu "Đã thu" ép mực san hô, và thẻ tin nhắc nợ trợ lý soạn. Số liệu và câu chữ là của
// tài khoản thử nghiệm và mẫu tin nhắc thật của hệ thống, không bịa. Bên dưới: câu nhắn thật, ảnh chụp thật của sản phẩm,
// kết thúc trên tấm mực bằng việc khách đến để làm: vào sổ nhà trọ.

import Link from "next/link";
import { ConDau, Logo } from "@/components/ui";

// Hóa đơn P3 tháng 10/2026 của tài khoản thử nghiệm (đúng từng khoản trên trang Hóa đơn của tài khoản đó)
const HOA_DON = [
  ["Tiền phòng", "2.800.000đ"],
  ["Điện, 11468 → 11630", "567.000đ"],
  ["Nước, 3 người", "300.000đ"],
  ["Wifi", "50.000đ"],
  ["Rác, 3 người", "60.000đ"],
  ["Gửi xe, 1 chiếc", "100.000đ"],
];

// Câu chủ trọ nhắn và việc trợ lý làm: đúng định dạng bản nháp của hệ thống (số liệu của tài khoản thử nghiệm)
const NHAN = [
  ["“phòng 3 điện 11718”", "Bản nháp: điện P3 tháng 11/2026, 11630 → 11718, dùng 88 số"],
  ["“trừ phòng 4 150k tiền bóng đèn”", "Bản nháp: P4 tháng 11/2026, trừ 150.000đ"],
  ["“ai còn nợ?”", "P2 còn 2.873.000đ, P5 còn 500.000đ, kèm tin nhắc để gửi Zalo"],
];

function VaoSo({ className = "", cotton }: { className?: string; cotton?: boolean }) {
  return (
    <Link
      href="/dang-nhap"
      className={`nut-the inline-flex min-h-12 items-center whitespace-nowrap rounded-[8px] px-6 text-base font-medium ${cotton ? "nut-cotton" : "nut-muc"} ${className}`}
    >
      Vào sổ nhà trọ
    </Link>
  );
}

/** Dấu ấn: giấy tờ trên bàn. Tờ hóa đơn cotton và thẻ tin nhắc, cùng một nguồn sáng từ trái. */
function BanGiayTo() {
  return (
    <div className="relative mx-auto w-full max-w-[560px] pb-24 lg:pb-28">
      <figure className="giay-cotton relative -rotate-[1.5deg] p-7 sm:p-8">
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="font-bien text-[2rem] leading-none">P3, tháng 10/2026</p>
            <p className="mt-1.5 text-sm text-muc-3">Lê Hoàng Cường</p>
          </div>
          <ConDau trangThai="da_thu" lon className="mr-1 mt-1" />
        </div>
        <table className="mt-7 w-full text-base">
          <tbody>
            {HOA_DON.map(([k, v]) => (
              <tr key={k} className="border-b border-vach">
                <td className="py-1.5 pr-3">{k}</td>
                <td className="py-1.5 text-right font-so text-[14px] tabular-nums">{v}</td>
              </tr>
            ))}
            <tr>
              <td className="pt-3 font-medium">Tổng</td>
              <td className="pt-3 text-right font-so text-[15px] font-medium tabular-nums">3.877.000đ</td>
            </tr>
          </tbody>
        </table>
        <p className="mt-5 text-xs text-muc-3">Chuyển khoản, nội dung là mã hóa đơn.</p>
        <figcaption className="sr-only">Hóa đơn phòng 3 tháng 10/2026 của tài khoản thử nghiệm, đã thu</figcaption>
      </figure>

      {/* Thẻ tin nhắc: đúng mẫu tin trợ lý soạn khi chủ trọ hỏi "soạn tin nhắc phòng 2" */}
      <figure className="giay-cotton absolute -bottom-2 right-0 w-[78%] rotate-[2.5deg] p-5 sm:-right-8">
        <blockquote className="text-[15px] leading-snug">
          Chào bạn, tiền phòng P2 tháng 10/2026 còn 2.873.000đ. Bạn xem chi tiết và chuyển khoản qua link này giúp mình nhé.
        </blockquote>
        <figcaption className="mt-3 text-xs text-muc-3">Tin nhắc trợ lý soạn sẵn, gửi qua Zalo</figcaption>
      </figure>
    </div>
  );
}

export default function Home() {
  return (
    <main className="flex-1">
      {/* Hero "Desk": mặt bàn nỉ, chữ bên trái, giấy tờ bên phải; vừa một màn hình */}
      <section className="ban">
        <div className="mx-auto max-w-[1320px] px-5">
          <header className="flex items-center justify-between py-5">
            <Logo className="text-2xl" />
            <Link href="/dang-nhap" className="rounded-[8px] px-3 py-2 text-[15px] font-medium text-muc-2 transition-colors duration-[120ms] hover:text-muc">
              Đăng nhập
            </Link>
          </header>
          <div className="grid min-h-[calc(100svh-5.5rem)] items-center gap-14 pb-14 pt-4 lg:max-h-[780px] lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
            <div>
              <h1 className="font-bien text-[3.25rem] leading-[1.02] sm:text-7xl lg:text-[88px] xl:text-[100px]">Cuối tháng, khỏi đi gõ cửa.</h1>
              <p className="mt-7 max-w-[32ch] text-2xl leading-relaxed text-muc-2">Chụp công tơ, nhắn một câu. Hóa đơn và mã QR tự lập.</p>
              <div className="mt-9 flex flex-wrap items-center gap-x-5 gap-y-3">
                <VaoSo />
                <p className="max-w-[28ch] text-sm text-muc-3">Ban giám khảo: dùng tài khoản thử nghiệm trong hướng dẫn.</p>
              </div>
            </div>
            <BanGiayTo />
          </div>
        </div>
      </section>

      {/* Câu nhắn thật và việc trợ lý làm */}
      <section className="mx-auto grid max-w-[1320px] gap-10 px-5 py-28 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
        <div>
          <h2 className="font-bien text-5xl leading-[1.04] xl:text-6xl">Nhắn như nhắn tin</h2>
          <p className="mt-4 max-w-[34ch] text-lg text-muc-2">Trợ lý hiểu tiếng Việt thường ngày và soạn sẵn từng thay đổi.</p>
        </div>
        <dl className="border-t border-muc">
          {NHAN.map(([cau, viec]) => (
            <div key={cau} className="grid gap-1 border-b border-vach py-5 sm:grid-cols-[minmax(0,2fr)_minmax(0,3fr)] sm:gap-6">
              <dt className="font-bien text-2xl">{cau}</dt>
              <dd className="text-[17px] leading-relaxed text-muc-2">{viec}</dd>
            </div>
          ))}
        </dl>
      </section>

      {/* Ảnh chụp thật: màn Tổng quan */}
      <section className="border-t border-vach">
        <div className="mx-auto max-w-[1320px] px-5 py-28">
          <h2 className="font-bien text-5xl leading-[1.04] xl:text-6xl">Cả dãy phòng trên một màn hình</h2>
          <p className="mt-4 max-w-[52ch] text-lg leading-relaxed text-muc-2">Ai chưa chốt số, ai còn nợ, hóa đơn nào chưa lập: nhìn là biết, bấm vào là làm.</p>
          <figure className="mt-12 overflow-hidden rounded-[8px] shadow-[var(--edge-stock),var(--cast-stock-lift)]">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src="/anh/tong-quan.jpg" width={2560} height={1440} loading="lazy" alt="Màn Tổng quan: số tiền còn phải thu và sổ phòng tháng này" className="h-auto w-full" />
          </figure>
        </div>
      </section>

      {/* Ảnh chụp thật: phía người thuê */}
      <section className="ban">
        <div className="mx-auto grid max-w-[1320px] items-center gap-14 px-5 py-28 md:grid-cols-[minmax(0,5fr)_minmax(0,6fr)]">
          <figure className="mx-auto w-full max-w-[340px] -rotate-[1.5deg] overflow-hidden rounded-[22px] shadow-[var(--edge-stock),var(--cast-stock-lift)]">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src="/anh/nguoi-thue.jpg" width={780} height={1520} loading="lazy" alt="Trang hóa đơn người thuê mở trên điện thoại: từng khoản tiền và mã VietQR" className="h-auto w-full" />
          </figure>
          <div className="max-w-[42ch]">
            <h2 className="font-bien text-5xl leading-[1.04] xl:text-6xl">Người thuê nhận một link</h2>
            <p className="mt-4 text-lg leading-relaxed text-muc-2">
              Mở ra là thấy từng khoản và mã VietQR đúng số tiền. Chuyển khoản có mã hóa đơn thì tự đánh dấu đã thu.
            </p>
          </div>
        </div>
      </section>

      {/* Kết trên tấm mực: điều quan trọng nhất, và việc khách đến để làm */}
      <section className="bg-bang text-chu-bang">
        <div className="mx-auto max-w-[1320px] px-5 py-28">
          <p className="max-w-[20ch] font-bien text-5xl leading-[1.04] sm:text-6xl">Trợ lý chỉ soạn nháp. Bạn bấm Duyệt mới có hiệu lực.</p>
          <p className="mt-5 max-w-[50ch] text-lg text-chu-bang/80">Tiền do bảng giá của bạn tính bằng máy tính. AI không tự cộng trừ.</p>
          <VaoSo cotton className="mt-10" />
        </div>
      </section>

      <footer className="mx-auto max-w-[1320px] px-5 py-8 text-sm text-muc-2">
        <p>Bài dự thi MoMo Tech Contest 2026. Dữ liệu trong các tài khoản thử nghiệm là dữ liệu giả.</p>
        <p>Chạy trên Amazon Nova, Amazon Bedrock AgentCore, AWS Lambda và DynamoDB.</p>
      </footer>
    </main>
  );
}

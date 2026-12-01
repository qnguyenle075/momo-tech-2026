// Trang giới thiệu. Theo Hallmark (github.com/Nutlope/hallmark): hero vừa một màn hình 1280×800 (tiêu đề, một câu, một nút),
// dấu ấn là sổ phòng (danh sách kẻ dòng có nhãn trạng thái, theme Ink); bên dưới cho xem thứ thật (câu nhắn thật, ảnh chụp thật của sản phẩm với dữ liệu thử),
// không khối ô icon, không số liệu bịa, kết thúc bằng việc khách đến để làm: vào sổ nhà trọ.

import Link from "next/link";
import { Logo, PhongTag } from "@/components/ui";

// Câu chủ trọ nhắn và việc trợ lý làm: đúng định dạng bản nháp của hệ thống (số liệu của tài khoản thử nghiệm)
const NHAN = [
  ["“phòng 3 điện 11718”", "Bản nháp: điện P3 tháng 11/2026, 11630 → 11718, dùng 88 số"],
  ["“trừ phòng 4 150k tiền bóng đèn”", "Bản nháp: P4 tháng 11/2026, trừ 150.000đ"],
  ["“ai còn nợ?”", "P2 còn 2.873.000đ, P5 còn 500.000đ, kèm tin nhắc để gửi Zalo"],
];

// Dấu ấn: trích đoạn sổ hóa đơn tháng 10/2026 của tài khoản thử nghiệm (đúng số trên trang Hóa đơn của tài khoản đó)
const SO = [
  { ma: "P1", ten: "Nguyễn Văn An", phu: "2 người", tien: "3.347.000đ", nhan: "Đã thu" },
  { ma: "P2", ten: "Trần Thị Bình", phu: "1 người", tien: "2.873.000đ", nhan: "Chưa thu" },
  { ma: "P3", ten: "Lê Hoàng Cường", phu: "3 người", tien: "3.877.000đ", nhan: "Đã thu" },
  { ma: "P5", ten: "Võ Thị Em", phu: "Còn 500.000đ", tien: "2.935.000đ", nhan: "Thu một phần" },
];
const NHAN_LOP: Record<string, string> = {
  "Đã thu": "bg-xanh-nen text-xanh",
  "Chưa thu": "text-muc-2 ring-1 ring-inset ring-vach-dam",
  "Thu một phần": "bg-mat-2 text-muc",
};

/** Dấu ấn: sổ hóa đơn dạng danh sách kẻ dòng với nhãn trạng thái (teal = đã thu, viền rỗng = chưa). */
function SoPhong() {
  return (
    <figure className="w-full">
      <p className="mb-2 text-sm text-muc-3">Hóa đơn tháng 10/2026</p>
      <ul className="border-t border-muc">
        {SO.map((r) => (
          <li key={r.ma} className="grid grid-cols-[2.5rem_minmax(0,1fr)_auto_auto] items-center gap-x-4 border-b border-vach py-3.5">
            <PhongTag ma={r.ma} />
            <span className="min-w-0">
              <span className="block truncate font-semibold">{r.ten}</span>
              <span className="text-sm text-muc-3">{r.phu}</span>
            </span>
            <span className="font-semibold tabular-nums">{r.tien}</span>
            <span className={`whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-semibold ${NHAN_LOP[r.nhan]}`}>{r.nhan}</span>
          </li>
        ))}
      </ul>
      <figcaption className="mt-2 text-sm text-muc-3">Ví dụ từ tài khoản thử nghiệm, dữ liệu giả.</figcaption>
    </figure>
  );
}

function VaoSo({ className = "", nguoc }: { className?: string; nguoc?: boolean }) {
  return (
    <Link
      href="/dang-nhap"
      // trên dải mực thì đảo màu (giấy trên mực), nếu không nút biến mất vào nền
      className={`inline-flex min-h-12 items-center whitespace-nowrap rounded-[10px] px-6 py-3 text-base font-semibold transition-colors duration-[120ms] active:translate-y-px ${
        nguoc ? "bg-giay text-muc hover:bg-mat-2" : "bg-muc text-giay hover:bg-muc-2"
      } ${className}`}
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

        {/* Hero: vừa một màn hình, chữ bên trái, sổ phòng bên phải (Ink: Settled hero, catalogue) */}
        <section className="grid min-h-[calc(100svh-5.5rem)] items-center gap-12 pb-12 pt-4 lg:max-h-[760px] lg:grid-cols-[minmax(0,1.05fr)_minmax(0,1fr)]">
          <div>
            <h1 className="font-bien text-6xl leading-[1.0] sm:text-7xl lg:text-[84px]">Thu tiền trọ trong vài phút.</h1>
            <p className="mt-6 max-w-[34ch] text-xl leading-relaxed text-muc-2">Chụp công tơ, nhắn một câu. Hóa đơn và mã QR tự lập.</p>
            <div className="mt-9 flex flex-wrap items-center gap-x-5 gap-y-3">
              <VaoSo />
              <p className="max-w-[30ch] text-sm text-muc-3">Ban giám khảo: dùng tài khoản thử nghiệm trong hướng dẫn.</p>
            </div>
          </div>
          <SoPhong />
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
          <img src="/anh/tong-quan.jpg" width={2560} height={1440} loading="lazy" alt="Màn Tổng quan: số tiền còn phải thu và dãy cửa phòng P1 đến P6 với mặt số công tơ" className="h-auto w-full" />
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
          <VaoSo nguoc className="mt-9" />
        </div>
      </section>

      <footer className="mx-auto max-w-6xl px-5 py-8 text-sm text-muc-2">
        <p>Bài dự thi MoMo Tech Contest 2026. Dữ liệu trong các tài khoản thử nghiệm là dữ liệu giả.</p>
        <p>Chạy trên Amazon Nova, Amazon Bedrock AgentCore, AWS Lambda và DynamoDB.</p>
      </footer>
    </main>
  );
}

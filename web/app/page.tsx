// Trang giới thiệu, theme Coral (Hallmark). Mọi con số, câu chữ và ảnh trên trang là của tài khoản thử nghiệm và của hệ thống
// thật (ảnh công tơ mẫu, bản nháp, mẫu tin nhắc, giao dịch đã khớp), không bịa.
// Thứ tự: hero "Desk" (giấy tờ trên bàn) → một tháng thu tiền kể bằng 3 khung (ảnh công tơ thật → trợ lý soạn nháp →
// người thuê mở link) → câu nhắn thật → ảnh màn Tổng quan → biên lai người thuê gửi, trợ lý đối chiếu → tấm mực: chỉ soạn nháp, 3 lớp an toàn.

import { Check, TriangleAlert } from "lucide-react";
import Link from "next/link";
import { Fragment } from "react";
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
  ["“phòng 4|điện 10111”", "Bản nháp:|điện P4 tháng 11/2026,|10020 → 10111,|dùng 91 số"],
  ["“trừ phòng 4|150k|tiền bóng đèn”", "Bản nháp:|P4 tháng 11/2026,|trừ 150.000đ"],
  ["“phòng 2|trả tiền đủ rồi”", "Bản nháp:|P2 đã thu 2.873.000đ|tiền phòng tháng 10/2026"],
  ["“ai còn nợ?”", "P2 còn 2.873.000đ,|P5 còn 500.000đ,|kèm tin nhắc soạn sẵn|để gửi Zalo"],
];

// Biên lai người thuê gửi: các mục code đối chiếu (đúng các kiểm tra trong service.bao_chuyen_khoan).
// Số tiền là hóa đơn P2 tháng 10/2026 của tài khoản thử nghiệm.
const DOI_CHIEU = ["Số tiền đúng 2.873.000đ", "Nội dung có mã hóa đơn", "Chuyển vào đúng tài khoản của bạn", "Không thấy dấu hiệu chỉnh sửa"];

const AN_TOAN = [
  ["Đọc ảnh|hai lần", "Mỗi ảnh công tơ|được đọc hai lần|và so với số tháng trước.|Số lệch thì|trợ lý nhắc bạn|xem lại."],
  ["Ảnh mờ|thì hỏi lại", "Không đọc chắc,|trợ lý nói rõ phòng nào|và nhờ bạn gõ số|hoặc chụp lại.|Không đoán."],
  ["Tiền do|máy tính tính", "Hóa đơn tính theo|bảng giá bạn đặt,|bằng phép tính cố định.|AI không tự cộng trừ."],
];

const MOT_THANG = [
  { buoc: "Chụp công tơ", cau: "Đứng trước đồng hồ,|chụp một tấm,|gửi kèm tên phòng." },
  { buoc: "Bấm Duyệt", cau: "Trợ lý đọc số,|trừ số tháng trước,|soạn sẵn bản nháp.|Bạn xem rồi|bấm Duyệt." },
  { buoc: "Gửi một link", cau: "Người thuê mở link,|thấy từng khoản|và mã VietQR|đúng số tiền." },
];

/**
 * Câu tiếng Việt chia theo CỤM ("|"): chỉ xuống dòng giữa các cụm, không cắt ngang một từ ghép ("Hóa / đơn").
 * Mỗi cụm là inline-block: vừa dòng thì đi nguyên cụm; dài hơn cả dòng (màn rất hẹp) thì tự xuống dòng bên trong, không tràn.
 */
function Cau({ chu }: { chu: string }) {
  return (
    <>
      {chu.split("|").map((c, i) => (
        <Fragment key={i}>
          {i > 0 && " "}
          <span className="inline-block max-w-full">{c}</span>
        </Fragment>
      ))}
    </>
  );
}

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
            <p className="whitespace-nowrap font-bien text-[1.5rem] leading-none sm:text-[2rem]">P3, tháng 10/2026</p>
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
        <p className="mt-5 text-xs text-muc-3"><Cau chu="Chuyển khoản,|nội dung là mã hóa đơn." /></p>
        <figcaption className="sr-only">Hóa đơn phòng 3 tháng 10/2026 của tài khoản thử nghiệm, đã thu</figcaption>
      </figure>

      {/* Thẻ tin nhắc: đúng mẫu tin trợ lý soạn khi chủ trọ hỏi "soạn tin nhắc phòng 2" */}
      <figure className="giay-cotton absolute -bottom-2 right-0 w-[78%] rotate-[2.5deg] p-5 sm:-right-3 xl:-right-8">
        <blockquote className="text-[15px] leading-snug">
          <Cau chu="Chào bạn,|tiền phòng P2 tháng 10/2026|còn 2.873.000đ.|Bạn xem chi tiết|và chuyển khoản|qua link này|giúp mình nhé." />
        </blockquote>
        <figcaption className="mt-3 text-xs text-muc-3"><Cau chu="Tin nhắc trợ lý soạn sẵn,|gửi qua Zalo" /></figcaption>
      </figure>
    </div>
  );
}

/** Thẻ bản nháp thật của hệ thống (đúng tấm ảnh công tơ P3 ở khung 1), đặt đè lên ảnh minh họa khung 2. */
function TheNhap() {
  return (
    <div className="giay-cotton absolute inset-x-4 bottom-4 p-4 sm:inset-x-5 sm:bottom-5">
      <p className="text-[15px] font-semibold">Bản nháp: điện P3 tháng 11/2026</p>
      <p className="mt-0.5 text-[15px] text-muc-2">
        <span className="font-so">11630 → 11718</span>, dùng 88 số
      </p>
      <div className="mt-3 flex gap-2" aria-hidden="true">
        <span className="nut-muc inline-flex min-h-9 items-center rounded-[8px] px-4 text-sm font-medium">Duyệt</span>
        <span className="nut-cotton inline-flex min-h-9 items-center rounded-[8px] px-4 text-sm font-medium">Bỏ</span>
      </div>
    </div>
  );
}

// Ảnh minh họa 3 bước (tạo bằng AI, không có chữ số): chỉ để tạo không khí; con số đè lên ảnh lấy từ ảnh và app thật
const ANH_BUOC = [
  { src: "/anh/buoc-1.jpg", w: 784, h: 980, alt: "Chủ trọ cầm điện thoại chụp công tơ điện ở hành lang nhà trọ (ảnh minh họa)" },
  { src: "/anh/buoc-2.jpg", w: 780, h: 975, alt: "Đôi tay bấm điện thoại bên cuốn sổ và ly trà (ảnh minh họa)" },
  { src: "/anh/buoc-3.jpg", w: 811, h: 1013, alt: "Người thuê đứng ở cửa phòng trọ, xem điện thoại (ảnh minh họa)" },
];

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
              <h1 className="font-bien text-[3.25rem] leading-[1.02] sm:text-7xl lg:text-[88px] xl:text-[100px]"><Cau chu="Cuối tháng,|khỏi đi|gõ cửa." /></h1>
              <p className="mt-7 max-w-[30ch] text-2xl leading-relaxed text-muc-2"><Cau chu="Chụp công tơ,|nhắn một câu.|Hóa đơn và mã QR|tự lập." /></p>
              <div className="mt-9 flex flex-wrap items-center gap-x-6 gap-y-3">
                <VaoSo />
                <a href="#mot-thang" className="text-base font-medium text-muc underline decoration-vach-dam underline-offset-4">
                  Xem một tháng thu tiền
                </a>
              </div>
            </div>
            <BanGiayTo />
          </div>
        </div>
      </section>

      {/* Một tháng thu tiền: ba khung liền nhau, cùng một phòng, cùng một con số */}
      <section id="mot-thang" className="mx-auto max-w-[1320px] scroll-mt-6 px-5 py-28">
        <h2 className="max-w-[18ch] font-bien text-5xl leading-[1.04] xl:text-6xl"><Cau chu="Một tháng|thu tiền,|ba lần chạm" /></h2>
        <p className="mt-5 max-w-[48ch] text-lg leading-relaxed text-muc-2">
          <Cau chu="Phòng 3, tháng 11.|Từ tấm ảnh chụp đồng hồ|tới lúc người thuê|có hóa đơn trong tay." />
        </p>
        <ol className="mt-14 grid gap-6 lg:grid-cols-3">
          {MOT_THANG.map((b, i) => (
            <li key={b.buoc} className="flex min-w-0 flex-col">
              <div className="giay-cotton-phang relative aspect-[4/5] overflow-hidden">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={ANH_BUOC[i].src}
                  width={ANH_BUOC[i].w}
                  height={ANH_BUOC[i].h}
                  loading="lazy"
                  alt={ANH_BUOC[i].alt}
                  className="h-full w-full object-cover"
                />
                {i === 0 && (
                  // ảnh công tơ THẬT gửi cho trợ lý, như tấm vừa chụp xong
                  <figure className="giay-cotton absolute bottom-4 left-4 w-[46%] p-2 sm:bottom-5 sm:left-5">
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img
                      src="/mau/dien-p3.jpg"
                      width={1080}
                      height={1920}
                      loading="lazy"
                      alt="Ảnh chụp công tơ điện phòng 3, mặt số 11718"
                      className="aspect-[4/3] w-full rounded-[6px] object-cover object-[50%_30%]"
                    />
                    <figcaption className="mt-1.5 flex items-baseline justify-between px-0.5 text-sm">
                      <span className="text-muc-2">Phòng 3</span>
                      <span className="font-so text-in">11718</span>
                    </figcaption>
                  </figure>
                )}
                {i === 1 && <TheNhap />}
                {i === 2 && (
                  // mã QR trên trang hóa đơn thật người thuê mở ra
                  <figure className="giay-cotton absolute bottom-4 left-4 w-[42%] p-2 sm:bottom-5 sm:left-5">
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img
                      src="/anh/nguoi-thue.jpg"
                      width={780}
                      height={1520}
                      loading="lazy"
                      alt="Trang hóa đơn người thuê mở trên điện thoại, có mã VietQR"
                      className="aspect-square w-full rounded-[6px] object-cover object-[50%_92%]"
                    />
                    <figcaption className="mt-1.5 px-0.5 text-sm text-muc-2"><Cau chu="Mã VietQR|trên link hóa đơn" /></figcaption>
                  </figure>
                )}
              </div>
              <div className="mt-5 grid grid-cols-[2.25rem_minmax(0,1fr)]">
                <span className="font-bien text-2xl leading-tight">{i + 1}</span>
                <div>
                  <h3 className="font-bien text-2xl leading-tight">{b.buoc}</h3>
                  <p className="mt-1.5 text-[17px] leading-relaxed text-muc-2">
                    <Cau chu={b.cau} />
                  </p>
                </div>
              </div>
            </li>
          ))}
        </ol>
      </section>

      {/* Câu nhắn thật và việc trợ lý làm */}
      <section className="ban">
        <div className="mx-auto grid max-w-[1320px] gap-10 px-5 py-28 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
          <div>
            <h2 className="font-bien text-5xl leading-[1.04] xl:text-6xl"><Cau chu="Nhắn|như nhắn tin" /></h2>
            <p className="mt-5 max-w-[34ch] text-lg leading-relaxed text-muc-2">
              <Cau chu="Viết tắt,|“2tr5”, “150k”, “phòng đó”:|trợ lý hiểu|tiếng Việt thường ngày|và soạn sẵn từng việc." />
            </p>
          </div>
          <dl className="border-t border-muc">
            {NHAN.map(([cau, viec]) => (
              <div key={cau} className="grid gap-1 border-b border-vach py-5 sm:grid-cols-[minmax(0,2fr)_minmax(0,3fr)] sm:gap-6">
                <dt className="font-bien text-2xl">
                  <Cau chu={cau} />
                </dt>
                <dd className="text-[17px] leading-relaxed text-muc-2">
                  <Cau chu={viec} />
                </dd>
              </div>
            ))}
          </dl>
        </div>
      </section>

      {/* Ảnh chụp thật: màn Tổng quan */}
      <section className="mx-auto max-w-[1320px] px-5 py-28">
        <div className="grid items-end gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
          <h2 className="font-bien text-5xl leading-[1.04] xl:text-6xl"><Cau chu="Cả dãy phòng|trên một|màn hình" /></h2>
          <p className="max-w-[46ch] text-lg leading-relaxed text-muc-2">
            <Cau chu="Ai chưa chốt số,|ai còn nợ,|tiền đã về bao nhiêu:|mở ra là biết,|bấm vào là làm." />
          </p>
        </div>
        <figure className="mt-12 overflow-hidden rounded-[10px] shadow-[var(--edge-stock),var(--cast-stock-lift)]">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/anh/tong-quan.jpg" width={2304} height={1296} loading="lazy" alt="Màn Tổng quan: số tiền còn phải thu, sổ phòng tháng này và việc cần làm" className="h-auto w-full" />
        </figure>
      </section>

      {/* Người thuê gửi biên lai: trợ lý đối chiếu, chủ trọ duyệt (dựng lại đúng bản nháp của hệ thống) */}
      <section className="ban">
        <div className="mx-auto grid max-w-[1320px] items-center gap-14 px-5 py-28 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
          <div>
            <h2 className="font-bien text-5xl leading-[1.04] xl:text-6xl">
              <Cau chu="Biên lai giả|không qua được" />
            </h2>
            <p className="mt-5 max-w-[38ch] text-lg leading-relaxed text-muc-2">
              <Cau chu="Chuyển khoản xong,|người thuê bấm|“Tôi đã chuyển khoản”|và gửi ảnh biên lai.|Trợ lý đối chiếu|số tiền, mã hóa đơn|và tài khoản nhận,|chỗ nào lệch|là báo ngay.|Bạn xem app ngân hàng|rồi mới bấm Duyệt." />
            </p>
          </div>
          <div className="grid gap-5">
            <div className="giay-cotton px-6 py-6 sm:px-8">
              <p className="text-[15px] text-muc-3">
                <Cau chu="Biên lai người thuê gửi" />
              </p>
              <p className="mt-1 font-bien text-2xl">
                <Cau chu="P2 báo đã chuyển khoản|tháng 10/2026" />
              </p>
              <ul className="mt-4 grid gap-2 border-t border-vach pt-4 sm:grid-cols-2">
                {DOI_CHIEU.map((x) => (
                  <li key={x} className="flex items-start gap-2 text-[15px]">
                    <Check className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
                    <Cau chu={x} />
                  </li>
                ))}
              </ul>
              <div className="mt-5 flex gap-2" aria-hidden="true">
                <span className="nut-muc inline-flex min-h-9 items-center rounded-[8px] px-4 text-sm font-medium">Duyệt</span>
                <span className="nut-cotton inline-flex min-h-9 items-center rounded-[8px] px-4 text-sm font-medium">Bỏ</span>
              </div>
            </div>
            <div className="giay-cotton-phang flex items-start gap-3 px-6 py-5 sm:px-8">
              <TriangleAlert className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
              <p className="text-[15px]">
                <b>
                  <Cau chu="Biên lai ghi 1.000.000đ,|hóa đơn còn 2.873.000đ." />
                </b>{" "}
                <span className="text-muc-2">
                  <Cau chu="Trợ lý báo lệch,|bạn quyết định." />
                </span>
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Kết trên tấm mực: điều quan trọng nhất, ba lớp an toàn, và việc khách đến để làm */}
      <section className="bg-bang text-chu-bang">
        <div className="mx-auto max-w-[1320px] px-5 py-28">
          <p className="max-w-[20ch] font-bien text-5xl leading-[1.04] sm:text-6xl xl:text-7xl"><Cau chu="Trợ lý|chỉ soạn nháp.|Bạn bấm Duyệt|mới có hiệu lực." /></p>
          <ul className="mt-14 grid gap-8 border-t border-chu-bang/25 pt-8 md:grid-cols-3">
            {AN_TOAN.map(([ten, cau]) => (
              <li key={ten}>
                <h3 className="font-bien text-2xl">
                  <Cau chu={ten} />
                </h3>
                <p className="mt-2 max-w-[34ch] text-[17px] leading-relaxed text-chu-bang/80">
                  <Cau chu={cau} />
                </p>
              </li>
            ))}
          </ul>
          <VaoSo cotton className="mt-14" />
        </div>
      </section>

      <footer className="mx-auto flex max-w-[1320px] flex-wrap items-center justify-between gap-3 px-5 py-8 text-sm text-muc-2">
        <Logo className="text-lg text-muc" />
        <p><Cau chu="Sổ thu tiền phòng trọ|có trợ lý ghi hộ." /></p>
      </footer>
    </main>
  );
}

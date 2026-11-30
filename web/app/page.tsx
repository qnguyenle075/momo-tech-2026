import { ArrowRight, Camera, ClipboardCheck, MessageSquareText, QrCode, ShieldCheck, Wallet } from "lucide-react";
import Link from "next/link";
import { ConDau, CongTo, Logo, PhongTag } from "@/components/ui";

const TINH_NANG = [
  { icon: Camera, tieu_de: "Chụp công tơ ngay tại phòng", mo_ta: "Bấm vào phòng, chụp dải số. Ảnh được đọc hai lần để đối chiếu; mờ hoặc lệch kỳ trước thì hỏi lại chứ không đoán." },
  { icon: MessageSquareText, tieu_de: "Nhắn như nhắn tin", mo_ta: "“Phòng 3 thêm 1 người, trừ 200k sửa vòi.” Trợ lý soạn sẵn thay đổi, bạn chỉ việc duyệt." },
  { icon: ClipboardCheck, tieu_de: "Không gì tự thay đổi", mo_ta: "Mọi thứ trợ lý làm là bản nháp. Tiền do máy tính tính theo bảng giá của bạn, không phải do AI ước lượng." },
  { icon: QrCode, tieu_de: "Mỗi phòng một link hóa đơn", mo_ta: "Người thuê mở link là thấy từng khoản và mã VietQR điền sẵn số tiền, nội dung chuyển khoản." },
  { icon: Wallet, tieu_de: "Tiền về tự khớp", mo_ta: "Chuyển khoản có mã hóa đơn thì tự chuyển sang Đã thu. Trả gộp, trả thiếu, quên ghi nội dung đều xử lý được." },
  { icon: ShieldCheck, tieu_de: "Biết ai còn nợ", mo_ta: "Hỏi “ai còn nợ?” là có danh sách cộng dồn mọi tháng, kèm tin nhắc nợ lịch sự để gửi Zalo." },
];

/** Hình chính: tờ hóa đơn phòng 3 có mặt số công tơ và con dấu "ĐÃ THU". */
function ToHoaDon() {
  const dong = [
    ["Tiền phòng", "2.800.000đ"],
    ["Điện (11.630 → 11.718)", "308.000đ"],
    ["Nước (3 người)", "300.000đ"],
    ["Wifi", "50.000đ"],
    ["Rác (3 người)", "60.000đ"],
  ];
  return (
    <div className="relative mx-auto w-full max-w-[420px] rotate-1 rounded-md bg-white p-6 text-muc shadow-[0_18px_40px_-12px_rgba(0,0,0,0.45)]">
      <div className="flex items-center gap-3">
        <PhongTag ma="P3" lon />
        <div>
          <p className="font-bien text-3xl font-semibold leading-none">Tháng 11/2026</p>
          <p className="mt-1 text-sm text-stone-600">Lê Hoàng Cường</p>
        </div>
      </div>
      <div className="mt-5 flex items-center justify-between gap-3 rounded-md bg-stone-100 px-3 py-2">
        <span className="text-sm text-stone-600">Công tơ điện</span>
        <CongTo so={11718} do="3" nho />
      </div>
      <table className="mt-4 w-full text-[15px]">
        <tbody>
          {dong.map(([k, v]) => (
            <tr key={k} className="border-b border-dashed border-stone-300">
              <td className="py-1.5">{k}</td>
              <td className="py-1.5 text-right tabular-nums">{v}</td>
            </tr>
          ))}
          <tr>
            <td className="pt-3 font-bien text-2xl font-semibold">Tổng</td>
            <td className="pt-3 text-right font-bien text-2xl font-semibold">3.518.000đ</td>
          </tr>
        </tbody>
      </table>
      <ConDau trangThai="da_thu" className="absolute right-7 top-9 scale-[1.5]" />
    </div>
  );
}

export default function Home() {
  return (
    <main className="flex-1 overflow-x-hidden">
      <section className="bg-bien-700 text-white">
        <div className="mx-auto max-w-6xl px-5 pb-16 pt-5">
          <header className="flex items-center justify-between">
            <Logo sang />
            <Link href="/dang-nhap" className="rounded-md px-3 py-2 text-[15px] font-medium text-white hover:bg-bien-800">
              Đăng nhập
            </Link>
          </header>

          <div className="mt-12 grid items-center gap-12 lg:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)]">
            <div>
              <h1 className="font-bien text-5xl font-semibold leading-[1.02] sm:text-6xl lg:text-7xl">Cuối tháng thu tiền trọ trong vài phút</h1>
              <p className="mt-5 max-w-xl text-lg leading-relaxed text-bien-50">
                Chụp công tơ từng phòng, nhắn một câu tiếng Việt. Hóa đơn tự lập, người thuê quét mã QR trả tiền, tiền về tự khớp. Bạn chỉ
                việc duyệt.
              </p>
              <div className="mt-8 flex flex-wrap items-center gap-4">
                <Link
                  href="/dang-nhap"
                  className="inline-flex min-h-12 items-center gap-2 rounded-md bg-white px-6 py-3 text-base font-semibold text-bien-800 hover:bg-bien-50"
                >
                  Vào sổ nhà trọ <ArrowRight className="h-5 w-5" />
                </Link>
                <span className="text-sm text-bien-100">Ban giám khảo: dùng tài khoản thử nghiệm trong hướng dẫn.</span>
              </div>
            </div>
            <ToHoaDon />
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-5 py-16">
        <h2 className="font-bien text-4xl font-semibold leading-tight">Một buổi tối cuối tháng, gói lại</h2>
        <div className="mt-8 grid gap-x-10 gap-y-8 sm:grid-cols-2 lg:grid-cols-3">
          {TINH_NANG.map((t) => (
            <div key={t.tieu_de} className="border-t-2 border-muc pt-4">
              <t.icon className="h-6 w-6 text-bien-700" />
              <h3 className="mt-3 text-lg font-semibold">{t.tieu_de}</h3>
              <p className="mt-1 text-[15px] leading-relaxed text-stone-700">{t.mo_ta}</p>
            </div>
          ))}
        </div>
      </section>

      <footer className="border-t border-stone-200 px-5 py-8 text-center text-sm text-stone-600">
        Bài dự thi MoMo Tech Contest 2026 · Dữ liệu trong các tài khoản thử nghiệm là dữ liệu giả
        <br />
        Amazon Nova · Amazon Bedrock AgentCore · AWS Lambda · DynamoDB
      </footer>
    </main>
  );
}

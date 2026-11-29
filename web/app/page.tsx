import { Camera, Check, MessageSquare, QrCode, ShieldCheck, Sparkles, TriangleAlert, Wallet } from "lucide-react";
import BatDau from "@/components/BatDau";
import { Logo } from "@/components/ui";

const TINH_NANG = [
  {
    icon: Camera,
    tieu_de: "Chụp đồng hồ, nói phòng nào",
    mo_ta: "Gửi ảnh kèm “phòng 3”. AI đọc chỉ số, phát hiện số bất thường và hỏi lại khi ảnh mờ.",
  },
  {
    icon: MessageSquare,
    tieu_de: "Nhắn như nhắn tin",
    mo_ta: "“Phòng 3 thêm 1 người, trừ 200k sửa vòi” — AI hiểu và soạn sẵn, bạn chỉ bấm Duyệt.",
  },
  {
    icon: QrCode,
    tieu_de: "Link hóa đơn có mã VietQR",
    mo_ta: "Mỗi phòng một link: chi tiết từng khoản, mã QR điền sẵn số tiền và nội dung chuyển khoản.",
  },
  {
    icon: Wallet,
    tieu_de: "Tiền về tự khớp",
    mo_ta: "Tiền vào tài khoản là hóa đơn tự chuyển “Đã thu”. Nội dung lộn xộn thì AI đoán giúp.",
  },
  {
    icon: TriangleAlert,
    tieu_de: "Cảnh báo biên lai giả",
    mo_ta: "Biên lai người thuê gửi được đối chiếu với tiền về thật. Không thấy tiền là cảnh báo ngay.",
  },
  {
    icon: ShieldCheck,
    tieu_de: "AI đề xuất, bạn quyết định",
    mo_ta: "AI không tự tính tiền và không tự sửa dữ liệu. Mọi thay đổi là bản nháp chờ bạn duyệt.",
  },
];

function DienThoaiMau() {
  return (
    <div className="relative mx-auto w-[300px] rounded-[2.4rem] bg-stone-900 p-2.5 shadow-2xl shadow-teal-900/20">
      <div className="rounded-[1.9rem] bg-stone-50 p-4">
        <div className="mb-4 flex items-center gap-2 text-sm font-semibold">
          <span className="grid h-7 w-7 place-items-center rounded-full bg-teal-700 text-white">
            <Sparkles className="h-3.5 w-3.5" />
          </span>
          Trợ lý Trọ Nhàn
        </div>
        <div className="space-y-2.5 text-[13px]">
          <div className="ml-auto w-fit max-w-[85%] rounded-2xl rounded-br-md bg-teal-700 px-3 py-2 text-white">
            <div className="mb-1.5 flex gap-1">
              <span className="h-12 w-12 rounded-lg bg-[linear-gradient(135deg,#d6d3d1,#a8a29e)]" />
              <span className="h-12 w-12 rounded-lg bg-[linear-gradient(135deg,#e7e5e4,#a8a29e)]" />
            </div>
            lần lượt phòng 1, 2 nha
          </div>
          <div className="w-fit max-w-[90%] rounded-2xl rounded-bl-md bg-white px-3 py-2 shadow-sm ring-1 ring-stone-900/5">
            Em đọc được P1: <b>1.450</b>, P2: <b>982</b>. Đã tạo 2 bản nháp, anh bấm Duyệt nhé.
          </div>
          <div className="rounded-2xl border border-amber-200 bg-amber-50 p-3">
            <p className="text-[11px] font-semibold uppercase tracking-wide text-amber-700">Chờ duyệt</p>
            <p className="mt-1 font-medium">Điện P1: 1.397 → 1.450</p>
            <div className="mt-2 flex gap-1.5">
              <span className="inline-flex items-center gap-1 rounded-lg bg-teal-700 px-2.5 py-1 text-xs font-medium text-white">
                <Check className="h-3 w-3" /> Duyệt
              </span>
              <span className="rounded-lg bg-white px-2.5 py-1 text-xs ring-1 ring-stone-300">Bỏ</span>
            </div>
          </div>
          <div className="w-fit max-w-[90%] rounded-2xl rounded-bl-md bg-white px-3 py-2 shadow-sm ring-1 ring-stone-900/5">
            💰 Tiền về <b>3.147.000đ</b> — đã khớp hóa đơn P1.
          </div>
        </div>
      </div>
    </div>
  );
}

export default function Home() {
  return (
    <main className="relative isolate flex-1 overflow-x-hidden">
      <div className="absolute inset-x-0 top-0 -z-10 h-[620px] bg-[radial-gradient(ellipse_at_top,rgba(20,184,166,0.14),transparent_65%)]" />
      <header className="mx-auto flex max-w-6xl items-center justify-between px-5 py-5">
        <Logo />
        <span className="hidden text-sm text-stone-500 sm:block">Trợ lý AI cho chủ phòng trọ</span>
      </header>

      <section className="mx-auto grid max-w-6xl items-center gap-12 px-5 pb-16 pt-6 lg:grid-cols-[1.15fr_1fr] lg:pt-12">
        <div>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-white px-3 py-1 text-sm font-medium text-teal-800 shadow-sm ring-1 ring-teal-600/15">
            <Sparkles className="h-3.5 w-3.5" /> Chạy trên Amazon Bedrock AgentCore
          </span>
          <h1 className="mt-5 text-4xl font-bold leading-[1.1] tracking-tight sm:text-5xl xl:text-[3.4rem]">
            <span className="lg:whitespace-nowrap">Cuối tháng tính tiền trọ,</span>
            <br />
            <span className="bg-gradient-to-r from-teal-700 to-emerald-500 bg-clip-text text-transparent">khỏi nhập liệu.</span>
          </h1>
          <p className="mt-5 max-w-xl text-lg leading-relaxed text-stone-600">
            Chụp đồng hồ điện nước và nhắn một câu tiếng Việt. AI lập hóa đơn, gửi mã QR cho người thuê, tự đối soát tiền về — bạn
            chỉ cần bấm duyệt.
          </p>
          <div className="mt-8">
            <BatDau />
          </div>
        </div>
        <DienThoaiMau />
      </section>

      <section className="border-t border-stone-200/70 bg-white/60">
        <div className="mx-auto max-w-6xl px-5 py-16">
          <h2 className="text-2xl font-bold tracking-tight">Một buổi tối cuối tháng, gói gọn trong vài phút</h2>
          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {TINH_NANG.map((t) => (
              <div key={t.tieu_de} className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-stone-900/5">
                <span className="grid h-10 w-10 place-items-center rounded-xl bg-teal-50 text-teal-700">
                  <t.icon className="h-5 w-5" />
                </span>
                <h3 className="mt-4 font-semibold">{t.tieu_de}</h3>
                <p className="mt-1.5 text-[15px] leading-relaxed text-stone-600">{t.mo_ta}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <footer className="py-8 text-center text-sm text-stone-500">
        Bài dự thi MoMo Tech Contest 2026 · Dữ liệu trong các tài khoản thử nghiệm là dữ liệu giả
        <br />
        Amazon Nova · Amazon Bedrock AgentCore · AWS Lambda · DynamoDB
      </footer>
    </main>
  );
}

import type { Metadata, Viewport } from "next";
import { Geist_Mono, Hanken_Grotesk, Tinos } from "next/font/google";
import "./globals.css";

// Theme Coral (Hallmark): General Sans không có chữ tiếng Việt nên dùng Hanken Grotesk (400, 500, 600);
// Geist Mono cho con số theo cột (chỉ số đồng hồ, tiền trong bảng)
const font = Hanken_Grotesk({
  variable: "--font-hanken",
  subsets: ["vietnamese", "latin"],
  weight: ["400", "500", "600"],
});
// Văn bản hợp đồng: Times New Roman; máy không có (Android, Linux) thì Tinos (cùng số đo chữ, đủ dấu tiếng Việt)
const vanBan = Tinos({
  variable: "--font-tinos",
  subsets: ["vietnamese", "latin"],
  weight: ["400", "700"],
});
const so = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["vietnamese", "latin"],
  weight: ["400", "500"],
});

export const metadata: Metadata = {
  title: "Trọ Nhàn: tính tiền phòng trọ",
  description: "Chụp công tơ, nhắn một câu: lập hóa đơn, gửi mã QR, đối soát tiền về cho chủ trọ.",
};

export const viewport: Viewport = { width: "device-width", initialScale: 1, themeColor: "#f4f1ee" };

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="vi" className={`${font.variable} ${so.variable} ${vanBan.variable} h-full antialiased`}>
      <body className="flex min-h-full flex-col bg-giay text-muc">
        {/* Bộ lọc "ép mực" cho con dấu Đã thu: đẩy một bờ tối vào nét chữ, mực loang không đều */}
        <svg aria-hidden="true" width="0" height="0" className="absolute">
          <filter id="ep-muc">
            <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="4" result="nhieu" />
            <feColorMatrix in="nhieu" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -1.6 1.35" result="loang" />
            <feComposite in="SourceGraphic" in2="loang" operator="in" result="muc" />
            <feOffset in="SourceAlpha" dx="0.6" dy="0.8" result="lech" />
            <feComposite in="SourceAlpha" in2="lech" operator="out" result="bo" />
            <feFlood floodOpacity="0.28" result="toi" />
            <feComposite in="toi" in2="bo" operator="in" result="bo-toi" />
            <feMerge>
              <feMergeNode in="muc" />
              <feMergeNode in="bo-toi" />
            </feMerge>
          </filter>
        </svg>
        {children}
      </body>
    </html>
  );
}

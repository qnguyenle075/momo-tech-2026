import type { Metadata, Viewport } from "next";
import { Barlow_Condensed, Be_Vietnam_Pro } from "next/font/google";
import "./globals.css";

const font = Be_Vietnam_Pro({
  variable: "--font-be-vietnam",
  subsets: ["vietnamese", "latin"],
  weight: ["400", "500", "600", "700"],
});

// Dáng chữ biển số nhà / mặt số công tơ: dùng cho tiêu đề, mã phòng và mọi con số lớn
const bien = Barlow_Condensed({
  variable: "--font-barlow",
  subsets: ["vietnamese", "latin"],
  weight: ["500", "600", "700"],
});

export const metadata: Metadata = {
  title: "Trọ Nhàn — tính tiền phòng trọ",
  description: "Chụp công tơ, nhắn một câu: lập hóa đơn, gửi mã QR, đối soát tiền về cho chủ trọ.",
};

export const viewport: Viewport = { width: "device-width", initialScale: 1, themeColor: "#1747a6" };

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="vi" className={`${font.variable} ${bien.variable} h-full antialiased`}>
      <body className="flex min-h-full flex-col bg-white text-muc">{children}</body>
    </html>
  );
}

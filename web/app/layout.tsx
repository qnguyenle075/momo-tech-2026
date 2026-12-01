import type { Metadata, Viewport } from "next";
import { Epilogue, IBM_Plex_Mono } from "next/font/google";
import "./globals.css";

// Theme Ink (Hallmark): Epilogue 700 cho tiêu đề và con số lớn, 400 cho nội dung; IBM Plex Mono chỉ cho chỉ số đồng hồ
const font = Epilogue({
  variable: "--font-epilogue",
  subsets: ["vietnamese", "latin"],
  weight: ["400", "500", "600", "700"],
});
const so = IBM_Plex_Mono({
  variable: "--font-plex-mono",
  subsets: ["vietnamese", "latin"],
  weight: ["400", "500"],
});

export const metadata: Metadata = {
  title: "Trọ Nhàn: tính tiền phòng trọ",
  description: "Chụp công tơ, nhắn một câu: lập hóa đơn, gửi mã QR, đối soát tiền về cho chủ trọ.",
};

export const viewport: Viewport = { width: "device-width", initialScale: 1, themeColor: "#fdfdfc" };

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="vi" className={`${font.variable} ${so.variable} h-full antialiased`}>
      <body className="flex min-h-full flex-col bg-giay text-muc">{children}</body>
    </html>
  );
}

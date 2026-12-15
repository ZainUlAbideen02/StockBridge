import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "StockBridge | B2B Surplus Inventory Marketplace",
  description:
    "Connect independent retail shops to sell, swap, or combine offers on surplus inventory before it becomes dead stock.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-white text-slate-900 antialiased">
        {children}
      </body>
    </html>
  );
}

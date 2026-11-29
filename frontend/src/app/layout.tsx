import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "RevAudit — E-Commerce Revenue Leakage & Profitability Analyzer",
  description:
    "Financial reconciliation, revenue leakage bridge, high-sales/low-contribution trap matrix, and audit-grade exception inspector.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark" suppressHydrationWarning>
      <body className="min-h-screen font-sans">{children}</body>
    </html>
  );
}

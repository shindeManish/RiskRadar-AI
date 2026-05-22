/**
 * Aura-Risk · frontend/app/layout.tsx
 * Root Next.js 15 App Router layout with global styles.
 */
import type { Metadata, Viewport } from "next";
import { Space_Mono, DM_Sans } from "next/font/google";
import "./globals.css";

const dmSans = DM_Sans({
  subsets: ["latin"],
  weight: ["300", "400", "500"],
  variable: "--font-dm-sans",
  display: "swap",
});

const spaceMono = Space_Mono({
  subsets: ["latin"],
  weight: ["400", "700"],
  variable: "--font-space-mono",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Aura-Risk | Multi-Agent Financial Intelligence",
  description: "Autonomous deep-dive financial risk analysis powered by a multi-agent AI mesh.",
  icons: { icon: "/favicon.ico" },
};

export const viewport: Viewport = {
  themeColor: "#050505",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${dmSans.variable} ${spaceMono.variable}`}>
      <body className="bg-[#050505] text-[#E8E8F0] antialiased">{children}</body>
    </html>
  );
}

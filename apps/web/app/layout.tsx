import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Impact Observatory | Market Response Research",
  description:
    "Historical large trade and market response research for Hyperliquid perpetual markets.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}

import type { Metadata } from "next";
import { Montserrat } from "next/font/google";
import "./globals.css";
import { LayoutClient } from "@/components/LayoutClient";

const montserrat = Montserrat({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Ask Shakespeare",
  description:
    "Explore the works of Shakespeare, find sources, and delve deeper into Shakespeare's timeless masterpieces.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className={montserrat.className}>
        <LayoutClient>{children}</LayoutClient>
      </body>
    </html>
  );
}

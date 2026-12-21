import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Legal Intelligence Console",
  description: "Tenant configuration, legal reviewer queue and compliance alerts.",
};

// System fonts only: builds must not depend on network font downloads (agent sandboxes block them).
export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}

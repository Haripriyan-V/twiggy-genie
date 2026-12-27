import type { Metadata } from "next";
import "./globals.css";
import { AppProvider } from "@/components/AppProvider";
import { Navbar } from "@/components/Navbar";

export const metadata: Metadata = {
  title: "Twiggy Genie — AI Food Ordering Powered by MCP",
  description:
    "Order safe, personalized meals in seconds using natural language, real restaurant menus, and authenticated MCP tools.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen flex flex-col bg-[#faf8f5] text-zinc-900">
        <AppProvider>
          <Navbar />
          <main className="flex-1">{children}</main>
        </AppProvider>
      </body>
    </html>
  );
}

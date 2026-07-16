import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "AgentVerse | AI Operating System",
  description: "Enterprise Multi-Agent AI Platform for autonomous complex task execution.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className={`${inter.className} antialiased min-h-screen selection:bg-primary selection:text-primary-foreground`}>
        {children}
      </body>
    </html>
  );
}

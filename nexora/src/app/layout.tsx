import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = { title: "NEXORA GLOBAL BUSINESS", description: "Connect, create and grow together." };
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) { return <html lang="en"><body>{children}</body></html>; }

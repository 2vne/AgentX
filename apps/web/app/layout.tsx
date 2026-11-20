import type { Metadata } from "next";
import { Fraunces, Inter } from "next/font/google";
import "./globals.css";
import { AppShell } from "@/components/shell/AppShell";
import { CitationProvider } from "@/components/citations/CitationContext";

const display = Fraunces({
  variable: "--font-display",
  subsets: ["latin"],
  display: "swap",
  axes: ["SOFT", "WONK"],
});

const body = Inter({
  variable: "--font-body",
  subsets: ["latin"],
  display: "swap",
});

export const metadata: Metadata = {
  title: "NegotiAgent — Autonomous AI Seller Agent | AgentX Techfest 2026–27",
  description:
    "Autonomous B2B commerce seller-agent platform for AgentX: Selling to Machines. Deterministic pricing and margin enforcement, zero policy violations, manipulation defense.",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    // en-IN so screen readers use Indian English for numbers and dates.
    <html lang="en-IN" suppressHydrationWarning>
      <head>
        {/*
          Applies the stored theme before first paint. Without this the page
          flashes the system theme, which is worse than a little inline script.
        */}
        <script
          dangerouslySetInnerHTML={{
            __html: `try{var t=localStorage.getItem('finpilot-theme');if(t==='light'||t==='dark')document.documentElement.setAttribute('data-theme',t)}catch(e){}`,
          }}
        />
      </head>
      <body className={`${display.variable} ${body.variable} antialiased`}>
        <CitationProvider>
          <AppShell>{children}</AppShell>
        </CitationProvider>
      </body>
    </html>
  );
}

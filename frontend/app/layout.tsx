import type { Metadata } from "next";
import { Fraunces, Work_Sans, Noto_Serif_Tamil, Noto_Serif_Devanagari } from "next/font/google";
import "./globals.css";

// Display font for English dish names — warm, characterful serif
const fraunces = Fraunces({
  subsets: ["latin"],
  variable: "--font-fraunces",
  weight: ["400", "500", "600"],
});

// Utility font for prices, allergen tags, small labels
const workSans = Work_Sans({
  subsets: ["latin"],
  variable: "--font-work-sans",
  weight: ["400", "500", "600"],
});

// Tamil script — chosen to visually rhyme with Fraunces' warmth
const notoTamil = Noto_Serif_Tamil({
  subsets: ["tamil"],
  variable: "--font-noto-tamil",
  weight: ["400", "600"],
});

// Devanagari (Hindi) script — same reasoning as Tamil
const notoDevanagari = Noto_Serif_Devanagari({
  subsets: ["devanagari"],
  variable: "--font-noto-devanagari",
  weight: ["400", "600"],
});

export const metadata: Metadata = {
  title: "MenuAI",
  description: "AI-generated menu cards from a single dish photo",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body
        className={`${fraunces.variable} ${workSans.variable} ${notoTamil.variable} ${notoDevanagari.variable} antialiased`}
      >
        {children}
      </body>
    </html>
  );
}
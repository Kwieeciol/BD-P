import { Geist_Mono, Space_Grotesk, Oxanium } from "next/font/google"

import "./globals.css"
import { ThemeProvider } from "@/components/theme-provider"
import { SiteHeader } from "@/components/site-header"
import { AuthProvider } from "@/hooks/use-auth"
import { cn } from "@/lib/utils"

const oxaniumHeading = Oxanium({
  subsets: ["latin", "latin-ext"],
  variable: "--font-heading",
})

const spaceGrotesk = Space_Grotesk({
  subsets: ["latin", "latin-ext"],
  variable: "--font-sans",
})

const fontMono = Geist_Mono({
  subsets: ["latin", "latin-ext"],
  variable: "--font-mono",
})

export const metadata = { title: "Ranking kebabów" }

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode
}>) {
  return (
    <html
      lang="pl"
      suppressHydrationWarning
      className={cn(
        "antialiased",
        fontMono.variable,
        "font-sans",
        spaceGrotesk.variable,
        oxaniumHeading.variable
      )}
    >
      <body>
        <ThemeProvider>
          <AuthProvider>
            <SiteHeader />
            <main className="mx-auto max-w-4xl px-4 py-8">{children}</main>
          </AuthProvider>
        </ThemeProvider>
      </body>
    </html>
  )
}

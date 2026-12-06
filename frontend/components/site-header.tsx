"use client"

import Link from "next/link"
import { useRouter } from "next/navigation"

import { useAuth } from "@/hooks/use-auth"
import { Button, buttonVariants } from "@/components/ui/button"

const ghost = buttonVariants({ variant: "ghost", size: "sm" })

export function SiteHeader() {
  const { user, logout } = useAuth()
  const router = useRouter()

  return (
    <header className="border-b">
      <div className="mx-auto flex min-h-14 max-w-4xl flex-wrap items-center justify-between gap-2 px-4 py-2">
        <Link href="/" className="font-heading text-lg font-semibold">
          Kebab Index
        </Link>
        <nav className="flex flex-wrap items-center gap-1">
          <Link href="/" className={ghost}>
            Rankingi
          </Link>
          <Link href="/nearby" className={ghost}>
            W pobliżu
          </Link>
          {user ? (
            <>
              {user.role === "admin" && (
                <Link href="/admin" className={ghost}>
                  Panel administratora
                </Link>
              )}
              <Link href="/venues/new" className={ghost}>
                Dodaj lokal
              </Link>
              <Link href="/profile" className={ghost}>
                {user.display_name}
              </Link>
              <Button
                variant="outline"
                size="sm"
                onClick={() => {
                  logout()
                  router.push("/")
                }}
              >
                Wyloguj
              </Button>
            </>
          ) : (
            <>
              <Link href="/login" className={ghost}>
                Zaloguj się
              </Link>
              <Link href="/register" className={buttonVariants({ size: "sm" })}>
                Zarejestruj się
              </Link>
            </>
          )}
        </nav>
      </div>
    </header>
  )
}

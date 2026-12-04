"use client"

import Link from "next/link"
import { useRouter } from "next/navigation"

import { useAuth } from "@/hooks/use-auth"
import { Button, buttonVariants } from "@/components/ui/button"

export function SiteHeader() {
  const { user, logout } = useAuth()
  const router = useRouter()

  return (
    <header className="border-b">
      <div className="mx-auto flex h-14 max-w-4xl items-center justify-between px-4">
        <Link href="/" className="font-heading text-lg font-semibold">
          Ranking kebabów
        </Link>
        <nav className="flex items-center gap-2">
          {user ? (
            <>
              <span className="text-sm text-muted-foreground">
                {user.display_name}
              </span>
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
              <Link
                href="/login"
                className={buttonVariants({ variant: "ghost", size: "sm" })}
              >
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

"use client"

import * as React from "react"
import Link from "next/link"
import { useRouter } from "next/navigation"

import { api } from "@/lib/api"
import { useAuth, type AuthUser } from "@/hooks/use-auth"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import {
  Field,
  FieldDescription,
  FieldGroup,
  FieldLabel,
} from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { Spinner } from "@/components/ui/spinner"

type LoginOut = { access_token: string; user: AuthUser }

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const isRegister = mode === "register"
  const { login } = useAuth()
  const router = useRouter()
  const [pending, setPending] = React.useState(false)
  const [error, setError] = React.useState<string | null>(null)

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const form = new FormData(e.currentTarget)
    const email = String(form.get("email"))
    const password = String(form.get("password"))
    setPending(true)
    setError(null)
    try {
      if (isRegister) {
        await api("/auth/register", {
          method: "POST",
          body: JSON.stringify({
            email,
            password,
            display_name: String(form.get("display_name")),
          }),
        })
      }
      const res = await api<LoginOut>("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      })
      login(res.access_token, res.user)
      router.push("/")
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setPending(false)
    }
  }

  return (
    <Card className="mx-auto w-full max-w-sm">
      <form onSubmit={submit} className="contents">
        <CardHeader>
          <CardTitle>{isRegister ? "Załóż konto" : "Zaloguj się"}</CardTitle>
          <CardDescription>
            {isRegister
              ? "Zarejestruj się, aby oceniać kebaby."
              : "Witaj ponownie."}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <FieldGroup>
            <Field>
              <FieldLabel htmlFor="email">E-mail</FieldLabel>
              <Input id="email" name="email" type="email" required />
            </Field>
            {isRegister && (
              <Field>
                <FieldLabel htmlFor="display_name">
                  Nazwa użytkownika
                </FieldLabel>
                <Input
                  id="display_name"
                  name="display_name"
                  required
                  minLength={3}
                  maxLength={50}
                  pattern="[A-Za-z0-9_]+"
                />
                <FieldDescription>
                  Litery, cyfry i podkreślenia.
                </FieldDescription>
              </Field>
            )}
            <Field>
              <FieldLabel htmlFor="password">Hasło</FieldLabel>
              <Input
                id="password"
                name="password"
                type="password"
                required
                minLength={isRegister ? 8 : undefined}
              />
            </Field>
            {error && (
              <Alert variant="destructive">
                <AlertDescription>{error}</AlertDescription>
              </Alert>
            )}
          </FieldGroup>
        </CardContent>
        <CardFooter className="flex flex-col gap-3">
          <Button type="submit" className="w-full" disabled={pending}>
            {pending && <Spinner data-icon="inline-start" />}
            {isRegister ? "Zarejestruj się" : "Zaloguj się"}
          </Button>
          <p className="text-sm text-muted-foreground">
            {isRegister ? "Masz już konto? " : "Nie masz konta? "}
            <Link
              href={isRegister ? "/login" : "/register"}
              className="underline"
            >
              {isRegister ? "Zaloguj się" : "Zarejestruj się"}
            </Link>
          </p>
        </CardFooter>
      </form>
    </Card>
  )
}
